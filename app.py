import streamlit as st

st.set_page_config(
    page_title="Herramientas de tweets",
    page_icon="🐦",
    layout="wide"
)

pages = [
    # st.Page("views/json2xlsx.py", title="JSON2XLSX", icon="🐦", default=True),
    # st.Page("views/unir_xlsx.py", title="Unir XLSX", icon="🧩"),
    st.Page("views/scraping_x_chrome.py", title="Scraping X (Chrome)", icon="🌐"),
    st.Page("views/dividir_xlsx.py", title="Dividir XLSX", icon="✂️"),
    st.Page("views/anotar_xlsx.py", title="Anotar tweets", icon="📝"),
    st.Page("views/consenso_xlsx.py", title="Consenso", icon="🧮"),
    st.Page("views/uploader.py", title="Almacenar en repositorio", icon="📝"),
]

try:
    nav = st.navigation(pages, position="top")
except TypeError:  # versiones antiguas de Streamlit sin position="top"
    nav = st.navigation(pages)

nav.run()
