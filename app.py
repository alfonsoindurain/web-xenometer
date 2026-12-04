import streamlit as st

st.set_page_config(
    page_title="Herramientas de tweets",
    page_icon="🐦",
    layout="centered"
)

pages = [
    st.Page("views/json2xlsx.py", title="JSON2XLSX", icon="🐦", default=True),
    st.Page("views/dividir_xlsx.py", title="Dividir XLSX", icon="✂️"),
    st.Page("views/unir_xlsx.py", title="Unir XLSX", icon="🧩"),
    
]

try:
    nav = st.navigation(pages, position="top")
except TypeError:  # versiones antiguas de Streamlit sin position="top"
    nav = st.navigation(pages)

nav.run()
