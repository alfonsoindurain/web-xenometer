"""Subida de ficheros a un repositorio PRIVADO de GitHub mediante la API (sin clon local).

Funciona en local (urllib) y en la versión web (stlite/Pyodide, con XMLHttpRequest
síncrono dentro del worker). Solo usa la librería estándar.
El token nunca se escribe en el log ni se guarda: se lee del formulario,
de scraper_config.json (solo local, ignorado por git) o de la variable GITHUB_TOKEN.
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from i18n import tr

API_BASE = "https://api.github.com"
API_VERSION = "2022-11-28"
IN_BROWSER = sys.platform == "emscripten"   # Pyodide / stlite (GitHub Pages)
MAX_BYTES = 50 * 1024 * 1024   # GitHub avisa a partir de 50 MB y bloquea a los 100 MB


class GitHubError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def parse_repo(repo):
    repo = (repo or "").strip()
    repo = re.sub(r"^https?://github\.com/", "", repo)
    repo = re.sub(r"\.git$", "", repo).strip("/")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(tr("gh.err.repo_format"))
    return repo


def _friendly(status, message):
    if status == 401:
        return tr("gh.err.401")
    if status == 403:
        return tr("gh.err.403", message=message)
    if status == 404:
        return tr("gh.err.404")
    return f"{message} ({status})" if status else message


def _parse_error(status, raw):
    try:
        message = json.loads(raw).get("message", raw)
    except Exception:
        message = raw
    return GitHubError(status, message)


def _request_urllib(method, url, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": "tweet-processor",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        raise _parse_error(e.code, e.read().decode("utf-8", "replace"))
    except urllib.error.URLError as e:
        raise GitHubError(0, tr("gh.err.connect", reason=e.reason))


def _request_browser(method, url, token, payload=None):
    """Petición desde el navegador (stlite). XMLHttpRequest síncrono: válido porque
    Python corre dentro de un Web Worker. Solo cabeceras permitidas por el CORS de GitHub
    (Authorization y Content-Type; no se envía X-GitHub-Api-Version)."""
    from js import XMLHttpRequest

    xhr = XMLHttpRequest.new()
    xhr.open(method, url, False)
    xhr.setRequestHeader("Authorization", f"Bearer {token}")
    xhr.setRequestHeader("Accept", "application/vnd.github+json")
    body = None
    if payload is not None:
        xhr.setRequestHeader("Content-Type", "application/json")
        body = json.dumps(payload)

    try:
        xhr.send(body)
    except Exception:
        raise GitHubError(0, tr("gh.err.connect_browser"))

    status = int(xhr.status)
    text = str(xhr.responseText or "")
    if status >= 400:
        raise _parse_error(status, text)
    return status, (json.loads(text) if text else {})


def _request(method, url, token, payload=None):
    if IN_BROWSER:
        return _request_browser(method, url, token, payload)
    return _request_urllib(method, url, token, payload)


def check_repo(token, repo, require_private=True):
    """Comprueba acceso al repo y que sea privado. Devuelve el JSON del repo."""
    repo = parse_repo(repo)
    try:
        _, info = _request("GET", f"{API_BASE}/repos/{repo}", token)
    except GitHubError as e:
        raise GitHubError(e.status, _friendly(e.status, str(e)))

    if require_private and not info.get("private", False):
        raise GitHubError(0, tr("gh.err.public"))

    perms = info.get("permissions")
    if isinstance(perms, dict) and not (perms.get("push") or perms.get("admin")):
        raise GitHubError(0, tr("gh.err.no_write"))

    return info


def upload_file(token, repo, path, content: bytes, message, branch=None):
    """Crea (o reemplaza) un fichero en el repo. Devuelve la URL del fichero en GitHub."""
    repo = parse_repo(repo)
    path = path.replace("\\", "/").strip("/")

    if len(content) > MAX_BYTES:
        raise GitHubError(0, tr("gh.err.too_big", path=path, mb=f"{len(content) / 1e6:.0f}",
                            limit=MAX_BYTES // (1024 * 1024)))

    url = f"{API_BASE}/repos/{repo}/contents/{urllib.parse.quote(path, safe='/')}"
    payload = {"message": message, "content": base64.b64encode(content).decode("ascii")}
    if branch:
        payload["branch"] = branch

    try:
        try:
            _, result = _request("PUT", url, token, payload)
        except GitHubError as e:
            if e.status != 422:
                raise
            # El fichero ya existe: se necesita el sha para reemplazarlo
            ref = f"?ref={urllib.parse.quote(branch)}" if branch else ""
            _, existing = _request("GET", url + ref, token)
            payload["sha"] = existing["sha"]
            _, result = _request("PUT", url, token, payload)
    except GitHubError as e:
        raise GitHubError(e.status, _friendly(e.status, str(e)))

    return result.get("content", {}).get("html_url", "")


# ---------------------------------------------------------------------------
# Helpers para las páginas de Streamlit
# ---------------------------------------------------------------------------

def settings_ui(saved, key_prefix="gh", default_folder="scraping", expanded=False, auto=True):
    import streamlit as st

    with st.expander(tr("gh.ui.title"), expanded=expanded):
        if auto:
            enabled = st.checkbox(
                tr("gh.ui.auto"),
                value=bool(saved.get("github_enabled", False)),
                key=f"{key_prefix}_enabled",
            )
        else:
            enabled = True
        repo = st.text_input(
            tr("gh.ui.repo"),
            value=saved.get("github_repo", ""),
            help=tr("gh.ui.repo_help"),
            key=f"{key_prefix}_repo",
        )
        c1, c2 = st.columns(2)
        folder = c1.text_input(tr("gh.ui.folder"), value=saved.get("github_folder", default_folder),
                               key=f"{key_prefix}_folder")
        branch = c2.text_input(tr("gh.ui.branch"), value=saved.get("github_branch", "data"),
                               key=f"{key_prefix}_branch")
        token_in = st.text_input(
            tr("gh.ui.token"),
            type="password",
            help=tr("gh.ui.token_help_browser" if IN_BROWSER else "gh.ui.token_help_local"),
            key=f"{key_prefix}_token",
        )

        settings = {
            "enabled": enabled,
            "repo": repo,
            "folder": folder,
            "branch": branch.strip() or None,
            "token": token_in.strip() or saved.get("github_token") or os.environ.get("GITHUB_TOKEN", ""),
        }

        if st.button(tr("gh.ui.test"), key=f"{key_prefix}_test"):
            try:
                info = preflight(settings, need_enabled=False)
                st.success(tr("gh.ui.test_ok", name=info["full_name"]))
            except Exception as e:
                st.error(str(e))

    return settings


def preflight(settings, need_enabled=True):
    """Valida token y repo ANTES de empezar el scraping. Lanza excepción si algo falla."""
    if need_enabled and not settings["enabled"]:
        return None
    if not settings["token"]:
        raise ValueError(tr("gh.err.no_token"))
    return check_repo(settings["token"], settings["repo"], require_private=True)


def push_files(settings, items, log=print, use_date=True):
    """Sube [(ruta_relativa, bytes), ...] a <carpeta>/[<AAAA-MM-DD>/]<ruta_relativa>.

    use_date=False omite la subcarpeta de fecha. Devuelve [(ruta_remota, url)]."""
    folder = (settings["folder"] or "").strip("/ ")
    day = date.today().strftime("%Y-%m-%d") if use_date else ""
    pushed = []

    for name, content in items:
        remote_path = "/".join(p for p in (folder, day, name) if p)
        url = upload_file(
            settings["token"], settings["repo"], remote_path, content,
            message=f"Añade {name}", branch=settings["branch"],
        )
        log(tr("gh.log.uploaded", path=remote_path))
        pushed.append((remote_path, url))

    return pushed
