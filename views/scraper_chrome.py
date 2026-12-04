"""Scraping de búsquedas de X con Playwright (Chrome/Chromium), sin extensiones.

Intercepta las respuestas JSON de la búsqueda de X (lo mismo que hace Zeeschuimer)
y guarda un NDJSON con el mismo formato, compatible con JSON2XLSX.

SOLO local. Se ejecuta como subproceso desde la página "Scraping X (Chrome)":
    python scraper_chrome.py --job job.json
"""
import argparse
import json
import random
import re
import time
import traceback
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote


@dataclass
class ScrapeConfig:
    profile_dir: str
    output_dir: str
    browser: str = "chrome"          # "chrome" (instalado) | "chromium" (de Playwright)
    target_tweets: int = 50
    initial_page_wait: float = 3.0
    scroll_step_pixels: int = 600
    scroll_delay_min: float = 1.5
    scroll_delay_max: float = 3.5
    post_scroll_delay: float = 1.5
    max_stuck_rounds: int = 5
    login_timeout: int = 300         # segundos para iniciar sesión a mano
    headless: bool = False


# ---------------------------------------------------------------------------
# Parsing de respuestas (sin dependencias de navegador: se puede testear solo)
# ---------------------------------------------------------------------------

def iter_tweet_results(node):
    """Recorre un JSON de X y devuelve cada tweet de la línea de tiempo."""
    if isinstance(node, dict):
        tr = node.get("tweet_results")
        if isinstance(tr, dict) and isinstance(tr.get("result"), dict) and "promotedMetadata" not in node:
            result = tr["result"]
            if result.get("__typename") == "TweetWithVisibilityResults" and isinstance(result.get("tweet"), dict):
                result = result["tweet"]
            if result.get("__typename") in (None, "Tweet") and "legacy" in result and result.get("rest_id"):
                yield result
        for value in node.values():
            yield from iter_tweet_results(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_tweet_results(value)


def make_item(result, nav_index, page_url, response_url, user_agent):
    """Item con la misma estructura que exporta Zeeschuimer."""
    now = int(time.time() * 1000)
    return {
        "nav_index": nav_index,
        "item_id": str(result["rest_id"]),
        "timestamp_collected": now,
        "last_updated": now,
        "source_platform": "twitter",
        "source_platform_url": page_url,
        "source_url": response_url,
        "user_agent": user_agent,
        "data": result,
    }


def slugify(text, max_len=40):
    slug = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return slug[:max_len] or "busqueda"


def save_ndjson(items, output_dir, query):
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"x_{stamp}_{slugify(query)}.ndjson"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return path


# ---------------------------------------------------------------------------
# Navegador
# ---------------------------------------------------------------------------

def open_context(playwright, cfg: ScrapeConfig):
    Path(cfg.profile_dir).mkdir(parents=True, exist_ok=True)
    kwargs = dict(
        user_data_dir=cfg.profile_dir,
        headless=cfg.headless,
        viewport={"width": 1280, "height": 900},
        ignore_default_args=["--enable-automation"],
    )
    if cfg.browser == "chrome":
        kwargs["channel"] = "chrome"
    return playwright.chromium.launch_persistent_context(**kwargs)


def ensure_logged_in(page, cfg: ScrapeConfig, log):
    from playwright.sync_api import TimeoutError as PWTimeout

    logged_selector = '[data-testid="AppTabBar_Home_Link"], [data-testid="SideNav_NewTweet_Button"]'

    page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=60000)
    try:
        page.wait_for_selector(logged_selector, timeout=15000)
        log("Sesión de X detectada.")
        return
    except PWTimeout:
        pass

    log(f"No hay sesión iniciada. Inicia sesión en la ventana de Chrome "
        f"(tienes {cfg.login_timeout} s)...")
    try:
        page.wait_for_selector(logged_selector, timeout=cfg.login_timeout * 1000)
    except PWTimeout:
        raise RuntimeError("No se detectó el inicio de sesión a tiempo.")
    log("Sesión iniciada correctamente.")


def scroll_until_target(page, captured, state, cfg: ScrapeConfig, log):
    last = 0
    stuck = 0

    while True:
        n = len(captured)
        log(f"Tweets capturados: {n}/{cfg.target_tweets}")

        if n >= cfg.target_tweets:
            log("Objetivo alcanzado")
            return n

        if state["rate_limited"]:
            log("X ha devuelto un límite de uso (429). Se detiene esta búsqueda.")
            return n

        page.evaluate(f"window.scrollBy(0, {cfg.scroll_step_pixels});")
        time.sleep(random.uniform(cfg.scroll_delay_min, cfg.scroll_delay_max))

        new = len(captured)
        stuck = stuck + 1 if new == last else 0

        if stuck >= cfg.max_stuck_rounds:
            log("No aparecen más tweets")
            return new

        last = new


def run_search(page, query, cfg: ScrapeConfig, log):
    captured = {}                  # item_id -> item (se conserva el orden de captura)
    state = {"rate_limited": False}
    user_agent = page.evaluate("navigator.userAgent")

    def on_response(resp):
        try:
            if "/SearchTimeline" not in resp.url:
                return
            if resp.status == 429:
                state["rate_limited"] = True
                return
            if resp.status != 200:
                return
            body = resp.json()
        except Exception:
            return
        for result in iter_tweet_results(body):
            rid = str(result["rest_id"])
            if rid not in captured:
                captured[rid] = make_item(result, len(captured), page.url, resp.url, user_agent)

    page.on("response", on_response)
    try:
        url = f"https://x.com/search?q={quote(query, safe='')}&src=typed_query&f=live"
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(cfg.initial_page_wait)

        final = scroll_until_target(page, captured, state, cfg, log)
        log(f"Scroll terminado con {final} tweets capturados")

        time.sleep(cfg.post_scroll_delay)
    finally:
        page.remove_listener("response", on_response)

    return list(captured.values())


def run_searches(searches, cfg: ScrapeConfig, log=print):
    """Ejecuta las búsquedas y devuelve la lista de NDJSON guardados."""
    from playwright.sync_api import sync_playwright

    files = []

    with sync_playwright() as p:
        context = open_context(p, cfg)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            ensure_logged_in(page, cfg, log)

            for query in searches:
                log("")
                log("==============================")
                log(f"Buscando: {query}")
                log("==============================")

                items = run_search(page, query, cfg, log)

                if not items:
                    log("No se capturó ningún tweet para esta búsqueda.")
                    continue

                path = save_ndjson(items, cfg.output_dir, query)
                log(f"Guardado: {path} ({len(items)} tweets)")
                files.append(path)

            log("")
            log("Todas las búsquedas completadas")
        finally:
            context.close()

    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", required=True, help="JSON con 'searches' y 'config'")
    args = parser.parse_args()

    job = json.loads(Path(args.job).read_text(encoding="utf-8"))
    cfg = ScrapeConfig(**job["config"])

    def log(msg):
        print(msg, flush=True)

    try:
        files = run_searches(job["searches"], cfg, log)
        print("__RESULT__" + json.dumps([str(f) for f in files]), flush=True)
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)


if __name__ == "__main__":
    main()
