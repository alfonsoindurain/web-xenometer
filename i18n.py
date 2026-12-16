"""Traducciones para todas las pestañas: selector de idioma + función tr()."""
import streamlit as st

from translations import DEFAULT_LANG, LANGUAGES, TEXTS

BG     = {"done": "#D1F8C1FF", "pending": "#FCD3806C"}
BORDER = {"done": "#0F5C2F", "pending": "#FCD3806C"}

def language_selector():
    st.sidebar.radio("🌐", list(LANGUAGES), format_func=LANGUAGES.get, key="lang", horizontal=True)


def current_lang():
    return st.session_state.get("lang", DEFAULT_LANG)


def _lookup(key):
    value = TEXTS.get(current_lang(), {}).get(key)
    return value if value not in (None, "") else TEXTS[DEFAULT_LANG].get(key)


def tr(key, **kwargs):
    text = _lookup(key)
    if text is None:
        return key
    return text.format(**kwargs) if kwargs else text


def tr_list(key):
    value = _lookup(key)
    return list(value) if value else []
