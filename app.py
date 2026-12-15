import streamlit as st
from i18n import language_selector, tr

st.set_page_config(
    page_title="Herramientas de tweets",
    page_icon="🐦",
    layout="wide"
)
language_selector()

pages = [
    # st.Page("views/json2xlsx.py", title="JSON2XLSX", icon="🐦", default=True),
    # st.Page("views/unir_xlsx.py", title="Unir XLSX", icon="🧩"),
    st.Page("views/scraping_x_chrome.py", title=tr("nav.scraping_x"), icon="🌐"),
    st.Page("views/dividir_xlsx.py", title=tr("nav.dividir"), icon="✂️"),
    st.Page("views/anotar_xlsx.py", title=tr("nav.anotar"), icon="📝"),
    st.Page("views/consenso_xlsx.py", title=tr("nav.consenso"), icon="🧮"),
    st.Page("views/uploader.py", title=tr("nav.uploader"), icon="📝"),
]

try:
    nav = st.navigation(pages, position="top")
except TypeError:  # versiones antiguas de Streamlit sin position="top"
    nav = st.navigation(pages)

nav.run()
