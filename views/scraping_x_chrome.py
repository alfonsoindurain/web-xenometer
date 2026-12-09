import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

st.title("🔎 Scraping X (Chrome)")

# --- Esta página solo funciona en local -------------------------------------
if sys.platform == "emscripten":  # Pyodide / stlite (GitHub Pages)
    st.warning(
        "Esta herramienta controla un Chrome real con Playwright, así que **no puede "
        "ejecutarse en la versión web**. Descarga el proyecto y ejecuta "
        "`streamlit run app.py` en tu PC para usarla."
    )
    st.stop()

try:
    import playwright  # noqa: F401
except ImportError:
    st.error("Falta Playwright. Instálalo con: `pip install playwright`")
    st.stop()

import pandas as pd

from tweets_utils import tweets_to_dataframe

ROOT = Path(__file__).resolve().parent.parent
SCRAPER = ROOT / "scraper_chrome.py"

# --- Configuración local opcional (no se sube al repo) ----------------------
CONFIG_FILE = ROOT / "scraper_config.json"
saved = {}
if CONFIG_FILE.exists():
    try:
        saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        st.warning("No se pudo leer scraper_config.json; se ignora.")

home = Path.home()
default_profile_dir = home / ".x_scraper_chrome_profile"
default_output_dir = home / "Downloads" / "x_scraping"

st.write(
    "Lanza búsquedas en X con un Chrome controlado por Playwright, captura las "
    "respuestas de la búsqueda (como hace Zeeschuimer) y guarda un NDJSON "
    "compatible con **JSON2XLSX**. Opcionalmente genera también el Excel."
)
st.info(
    "**Primera vez:** pulsa «Abrir Chrome para iniciar sesión», entra en X con la cuenta "
    "de test en esa ventana (un Chrome normal, sin automatizar), ciérralo del todo y "
    "después lanza el scraping. El scraper solo reutiliza esa sesión; nunca inicia sesión él."
)

st.divider()

# --- Búsquedas ---------------------------------------------------------------
terms_text = st.text_area(
    "Términos de búsqueda (uno por línea)",
    value="extranjeros",
    height=100
)

col1, col2, col3 = st.columns(3)
lang = col1.text_input("Idioma (lang)", value="es", help="Déjalo vacío para no filtrar por idioma")
since = col2.date_input("Desde (since)", value=date.today() - timedelta(days=7))
until = col3.date_input("Hasta (until)", value=date.today(), help="X trata esta fecha como exclusiva")


def build_query(term):
    parts = [term.strip()]
    if lang.strip():
        parts.append(f"lang:{lang.strip()}")
    parts.append(f"since:{since:%Y-%m-%d}")
    parts.append(f"until:{until:%Y-%m-%d}")
    return " ".join(parts)


terms = [t for t in terms_text.splitlines() if t.strip()]
queries = [build_query(t) for t in terms]

if queries:
    st.caption("Consultas que se lanzarán:")
    st.code("\n".join(queries), language=None)

target = st.number_input("Tweets objetivo por búsqueda", min_value=1, value=50, step=10)
make_excel = st.checkbox("Generar también el Excel al terminar", value=True)

# --- Ajustes avanzados -------------------------------------------------------
with st.expander("Ajustes del navegador y del ritmo"):
    browser_label = st.selectbox(
        "Navegador",
        ["Chrome instalado en el equipo", "Chromium de Playwright"],
        help="Chromium requiere ejecutar antes: playwright install chromium"
    )
    profile_dir = st.text_input(
        "Carpeta del perfil del scraper",
        value=saved.get("chrome_profile_dir", str(default_profile_dir)),
        help="Perfil propio y separado del tuyo; aquí queda guardada la sesión de X."
    )
    output_dir = st.text_input("Carpeta de salida", value=saved.get("output_dir", str(default_output_dir)))

    c1, c2, c3 = st.columns(3)
    delay_min = c1.number_input("Pausa mínima entre scrolls (s)", min_value=0.5, value=1.5, step=0.5)
    delay_max = c2.number_input("Pausa máxima entre scrolls (s)", min_value=0.5, value=3.5, step=0.5)
    scroll_step = c3.number_input("Píxeles por scroll", min_value=100, value=600, step=100)



def find_chrome():
    candidates = [
        os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return shutil.which("chrome") or shutil.which("google-chrome")


if browser_label.startswith("Chrome"):
    if st.button("Abrir Chrome para iniciar sesión"):
        chrome_path = find_chrome()
        if not chrome_path:
            st.error("No se encontró Chrome en las rutas habituales.")
        else:
            subprocess.Popen([
                chrome_path,
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "https://x.com/login",
            ])
            st.info(
                "Chrome abierto con el perfil del scraper. Inicia sesión, **cierra todas las "
                "ventanas de ese Chrome** y entonces pulsa «Iniciar scraping»."
            )
else:
    st.caption("El botón de inicio de sesión solo está disponible con «Chrome instalado en el equipo».")

# --- Ejecución ---------------------------------------------------------------
missing = []
if not terms:
    missing.append("al menos un término de búsqueda")
if since > until:
    missing.append("un rango de fechas válido (desde ≤ hasta)")
if delay_min > delay_max:
    missing.append("pausa mínima ≤ pausa máxima")

if missing:
    st.caption("Falta: " + ", ".join(missing) + ".")

if st.button("Iniciar scraping", type="primary", disabled=bool(missing)):

    job = {
        "searches": queries,
        "config": {
            "profile_dir": profile_dir,
            "output_dir": output_dir,
            "browser": "chrome" if browser_label.startswith("Chrome") else "chromium",
            "target_tweets": int(target),
            "scroll_delay_min": float(delay_min),
            "scroll_delay_max": float(delay_max),
            "scroll_step_pixels": int(scroll_step),
        },
    }

    st.session_state["chrome_files"] = []
    st.session_state["chrome_xlsx"] = None

    lines = []
    log_box = st.empty()

    def log(msg):
        lines.append(str(msg))
        log_box.code("\n".join(lines[-200:]), language=None)

    job_path = None
    result_files = None

    try:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(job, f)
            job_path = f.name

        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}

        with st.spinner("Scraping en curso... no interactúes con la página ni cierres Chrome."):
            proc = subprocess.Popen(
                [sys.executable, "-u", str(SCRAPER), "--job", job_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                cwd=str(ROOT),
            )
            for line in proc.stdout:
                line = line.rstrip()
                if line.startswith("__RESULT__"):
                    result_files = json.loads(line[len("__RESULT__"):])
                else:
                    log(line)
            proc.wait()

        if proc.returncode != 0:
            st.error("El scraping terminó con un error (revisa el log).")
        elif not result_files:
            st.warning("Terminado, pero no se capturó ningún tweet.")
        else:
            st.session_state["chrome_files"] = result_files
            st.success(f"Terminado: {len(result_files)} fichero(s) NDJSON.")

            if make_excel:
                tweets = []
                for path in result_files:
                    with open(path, encoding="utf-8-sig") as fh:
                        tweets.extend(json.loads(l) for l in fh if l.strip())

                df = tweets_to_dataframe(tweets)
                buffer = io.BytesIO()
                df.to_excel(buffer, index=False)
                xlsx_bytes = buffer.getvalue()

                xlsx_path = Path(output_dir) / (Path(result_files[0]).stem + ".xlsx")
                xlsx_path.write_bytes(xlsx_bytes)

                st.session_state["chrome_xlsx"] = {
                    "name": xlsx_path.name,
                    "bytes": xlsx_bytes,
                    "rows": len(df),
                    "preview": df.head(10),
                }

    except Exception as e:
        st.error(f"An error occurred: {e}")
    finally:
        if job_path:
            try:
                os.unlink(job_path)
            except OSError:
                pass

# --- Resultados (en session_state para sobrevivir a los reruns) --------------
files = [Path(f) for f in st.session_state.get("chrome_files", [])]
xlsx = st.session_state.get("chrome_xlsx")

if files:
    st.subheader("Ficheros NDJSON")
    for i, f in enumerate(files):
        c1, c2 = st.columns([3, 1])
        c1.write(f"`{f}`")
        if f.exists():
            c2.download_button("Descargar", data=f.read_bytes(), file_name=f.name, key=f"chrome_dl_{i}")

if xlsx:
    st.subheader("Excel")
    st.write(f"{xlsx['rows']} tweets · guardado también en la carpeta de salida como `{xlsx['name']}`")
    st.dataframe(xlsx["preview"], use_container_width=True)
    st.download_button(
        "Descargar Excel",
        data=xlsx["bytes"],
        file_name=xlsx["name"],
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="chrome_dl_xlsx",
    )
