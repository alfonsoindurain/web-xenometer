
import annotation_template as at
import github_storage as gh
from pathlib import Path
import streamlit as st


S = st.session_state

lines = []
log_box = st.empty()

def log(msg):
        lines.append(str(msg))
        log_box.code("\n".join(lines[-200:]), language=None)

def upload_screen():
    st.title("📝 Upload File")
    st.write(
        "Sube el archivo que quieras añadir al repositorio"
    )
    up = st.file_uploader(
        "Archivo .xlsx",
        type=["xlsx"],
        help="Vale el Excel del scraping (resultado_scraping_ronda_X.xlsx), un fichero ya dividido "
             "(T1_R12_….xlsx) o un Excel de anotación.",
        accept_multiple_files=True
    )
    if not up:
        st.info("Sube un archivo para empezar.")
        return

    st.success(f"**{len(up)} archivos detectados**")

    return up

up = upload_screen()

saved = {}
gh_settings = gh.settings_ui(saved, key_prefix="chrome", expanded=True, auto=False)

if up and st.button("Upload", type="primary"):

    try:
        gh.preflight(gh_settings)
    except Exception as e:
        st.error(f"GitHub: {e}")
        st.stop()

    try:
        items = [(p.name, p.getvalue()) for p in up]
        log("")
        log("Subiendo a GitHub (repo privado)...")
        pushed = gh.push_files(gh_settings, items, log)
        st.session_state["chrome_pushed"] = pushed
        st.success(f"Subidos {len(pushed)} fichero(s) a GitHub.")
    except Exception as e:
        st.error(f"No se pudo subir a GitHub: {e}")