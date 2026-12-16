import annotation_template as at
import github_storage as gh
from pathlib import Path
import streamlit as st

from i18n import tr

S = st.session_state

lines = []
log_box = st.empty()

def log(msg):
    lines.append(str(msg))
    log_box.code("\n".join(lines[-200:]), language=None)

def upload_screen():
    st.title(tr("subir.title"))
    st.write(tr("subir.intro"))
    up = st.file_uploader(
        tr("subir.label"),
        type=["xlsx"],
        help=tr("subir.help"),
        accept_multiple_files=True
    )
    if not up:
        st.info(tr("subir.prompt"))
        return

    st.success(tr("subir.detected", n=len(up)))
    return up

up = upload_screen()

saved = {}
gh_settings = gh.settings_ui(saved, key_prefix="chrome", expanded=True, auto=False)

if up and st.button(tr("subir.button"), type="primary"):

    try:
        gh.preflight(gh_settings)
    except Exception as e:
        st.error(tr("subir.error.github", error=e))
        st.stop()

    try:
        items = [(p.name, p.getvalue()) for p in up]
        log("")
        log(tr("subir.log.uploading"))
        pushed = gh.push_files(gh_settings, items, log)
        st.session_state["chrome_pushed"] = pushed
        st.success(tr("subir.success", n=len(pushed)))
    except Exception as e:
        st.error(tr("subir.error.upload", error=e))