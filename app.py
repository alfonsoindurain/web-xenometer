import streamlit as st
from i18n import language_selector, tr

st.set_page_config(
    page_title="Herramientas de tweets",
    page_icon="🐦",
    layout="wide"
)
language_selector()

pages = [
    st.Page("views/anotar_xlsx.py", title=tr("nav.anotar"), icon="📝"),
    st.Page("views/consenso_xlsx.py", title=tr("nav.consenso"), icon="🧮"),
    st.Page("views/uploader.py", title=tr("nav.uploader"), icon="📝"),
]

try:
    nav = st.navigation(pages, position="top")
except TypeError:  # versiones antiguas de Streamlit sin position="top"
    nav = st.navigation(pages)

nav.run()
