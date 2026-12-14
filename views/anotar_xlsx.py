import html
import re

import streamlit as st

import annotation_template as at

S = st.session_state

RATING_LABELS = ["−3", "−2", "−1", "0", "+1", "+2", "+3"]
RATING_TO_VALUE = dict(zip(RATING_LABELS, at.RATING_VALUES))
VALUE_TO_RATING = {v: k for k, v in RATING_TO_VALUE.items()}
YES_NO = {"Sí": "Yes", "No": "No"}
YES_NO_LABEL = {v: k for k, v in YES_NO.items()}
CONF = {"Alto": "High", "Medio": "Medium", "Bajo": "Low"}
CONF_LABEL = {v: k for k, v in CONF.items()}
GUIDE = at.guide_by_rating()


def rerun():
    (getattr(st, "rerun", None) or st.experimental_rerun)()


# ---------------------------------------------------------------------------
# Estado y utilidades
# ---------------------------------------------------------------------------
def is_done(t):
    if t["foreign"] is None:
        return False
    return t["foreign"] == "No" or (t["rating"] is not None and t["conf"] is not None)


def summary_text(t):
    if not is_done(t):
        return "Pendiente"
    parts = [YES_NO_LABEL.get(t["foreign"], "")]
    if t["rating"] is not None:
        parts.append(VALUE_TO_RATING[t["rating"]])
    if t["conf"] is not None:
        parts.append(CONF_LABEL[t["conf"]])
    return "✓ " + " · ".join(parts)


def keys_for(i):
    return {k: f"{k}_{i}" for k in ("foreign", "rating", "conf", "reason", "comments", "vis", "visdesc")}


def sync(i):
    """Copia los valores de los widgets del tweet i a la lista de tweets."""
    if not (0 <= i < len(S.get("ann_tweets", []))):
        return
    k = keys_for(i)
    if k["foreign"] not in S:          # ese tweet no está pintado: nada que copiar
        return
    t = S.ann_tweets[i]
    t["foreign"] = YES_NO.get(S.get(k["foreign"]))
    t["rating"] = RATING_TO_VALUE.get(S.get(k["rating"]))
    t["conf"] = CONF.get(S.get(k["conf"]))
    t["reason"] = S.get(k["reason"]) or ""
    t["comments"] = S.get(k["comments"]) or ""
    vis = S.get(k["vis"])
    t["visual_has"] = True if vis == "Sí" else False if vis == "No" else None
    t["visual_desc"] = S.get(k["visdesc"]) or ""


def seed(i):
    """Carga en los widgets del tweet i lo que ya está guardado."""
    t, k = S.ann_tweets[i], keys_for(i)
    values = {
        k["foreign"]: YES_NO_LABEL.get(t["foreign"]),
        k["rating"]: VALUE_TO_RATING.get(t["rating"]),
        k["conf"]: CONF_LABEL.get(t["conf"]),
        k["reason"]: t["reason"] or None,
        k["comments"]: t["comments"] or None,
        k["vis"]: "Sí" if t["visual_has"] else "No" if t["visual_has"] is False else None,
        k["visdesc"]: t["visual_desc"] or None,
    }
    for key, value in values.items():
        if key not in S and value is not None:
            S[key] = value


def goto(j):
    sync(S.ann_cur)
    S.ann_cur = max(0, min(j, len(S.ann_tweets) - 1))


def reset_session():
    for key in [k for k in S.keys() if k.startswith(("ann_", "foreign_", "rating_", "conf_", "reason_",
                                                       "comments_", "vis_", "visdesc_"))]:
        del S[key]


# ---------------------------------------------------------------------------
# Guía de clasificación (pop-up)
# ---------------------------------------------------------------------------
def render_guide(selected):
    st.caption("Cada valor tiene varias descripciones posibles.")
    left, right = st.columns(2)
    for column, values in ((left, ["-3", "-2", "-1"]), (right, ["0", "1", "2", "3"])):
        with column:
            for v in values:
                items = GUIDE.get(v, [])
                box = st.container(border=True) if v == selected else st.container()
                with box:
                    mark = " · seleccionado" if v == selected else ""
                    st.markdown(f"**{VALUE_TO_RATING[v]}** · {len(items)} descripciones{mark}")
                    st.markdown("\n".join(f"- {d}" for d in items))


_dialog = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
guide_dialog = None
if _dialog is not None:
    try:
        @_dialog("Guía de clasificación", width="large")
        def guide_dialog(selected):
            render_guide(selected)
    except TypeError:                      # versiones sin el parámetro width
        @_dialog("Guía de clasificación")
        def guide_dialog(selected):
            render_guide(selected)


# ---------------------------------------------------------------------------
# Pantalla 1: subir el archivo
# ---------------------------------------------------------------------------
def upload_screen():
    st.title("📝 Anotar tweets")
    st.write(
        "Sube el Excel con los tweets. De él se leen el número, el contenido, el enlace y el "
        "usuario de cada uno. Todo se procesa en tu navegador."
    )
    up = st.file_uploader(
        "Archivo .xlsx",
        type=["xlsx"],
        help="Vale el Excel del scraping (resultado_scraping_ronda_X.xlsx), un fichero ya dividido "
             "(T1_R12_….xlsx) o un Excel de anotación empezado."
    )
    if not up:
        st.info("Sube un archivo para empezar.")
        return

    try:
        base, tweets, kind = at.load_any(up.getvalue())
    except Exception as e:
        st.error(f"No se pudo leer el archivo: {e}")
        return

    if not tweets:
        st.warning("El archivo no contiene tweets.")
        return

    done = sum(is_done(t) for t in tweets)
    origin = ("Excel de anotación" if kind == "plantilla"
              else "Excel del scraping (se convierte al formato de anotación)")
    st.success(f"**{up.name}** · {len(tweets)} tweets leídos · {done} ya anotados")
    st.caption(origin + ". Columnas detectadas: ✓ Número · ✓ Contenido · ✓ Enlace · ✓ Usuario")

    keep = st.checkbox("Conservar lo ya anotado y continuar donde lo dejaste", value=True)

    if st.button("Empezar a anotar →", type="primary"):
        if not keep:
            for t in tweets:
                t.update(foreign=None, rating=None, reason="", conf=None,
                         visual_has=None, visual_desc="", comments="")
        pending = next((i for i, t in enumerate(tweets) if not is_done(t)), 0)
        S.ann_tweets, S.ann_base, S.ann_name, S.ann_cur = tweets, base, up.name, pending
        rerun()


# ---------------------------------------------------------------------------
# Pantalla 2: anotar
# ---------------------------------------------------------------------------
def tweet_box(t):
    url = t["url"] if t["url"].startswith("http") else ""
    link = f'<a href="{html.escape(url, quote=True)}" target="_blank">Ver en X</a>' if url else ""
    text = html.escape(t["text"]).replace("\n", "<br>")
    st.markdown(
        '<div style="background:#E8F0FA;border:1px solid #B9CDE8;border-radius:10px;padding:16px 18px;color:#14233A">'
        '<div style="display:flex;justify-content:space-between;font-size:13px;color:#2D4A70;margin-bottom:10px">'
        f'<span><b>{html.escape(t["num"])}</b> · @{html.escape(t["user"])}</span>{link}</div>'
        f'<div style="font-size:17px;line-height:1.5">{text}</div></div>',
        unsafe_allow_html=True,
    )


def summary_card(i):
    t = S.ann_tweets[i]
    with st.container(border=True):
        c1, c2 = st.columns([4, 2])
        preview = t["text"].replace("\n", " ")
        c1.markdown(f"**{t['num']}** · @{t['user']} · {preview[:70]}{'…' if len(preview) > 70 else ''}")
        c2.markdown(summary_text(t))


def annotate_screen():
    tweets = S.ann_tweets
    total = len(tweets)
    sync(S.ann_cur)                      # guarda lo último que se tocó
    cur = S.ann_cur
    done = sum(is_done(t) for t in tweets)

    # ---- barra lateral: saltar entre tweets ----
    with st.sidebar:
        st.markdown(f"**{S.ann_name}**")
        st.progress(done / total if total else 0.0)
        st.caption(f"{done} / {total} anotados")
        mode = st.radio("Mostrar", ["Todos", "Pendientes", "Hechos"], horizontal=True, key="ann_filter")
        with st.container(height=380):
            for i, t in enumerate(tweets):
                finished = is_done(t)
                if (mode == "Pendientes" and finished) or (mode == "Hechos" and not finished):
                    continue
                icon = "●" if i == cur else "✓" if finished else "○"
                st.button(f"{icon} {t['num']} · @{t['user']}", key=f"jump_{i}", on_click=goto, args=(i,),
                          use_container_width=True, type="primary" if i == cur else "secondary")
        st.divider()

        m = re.match(r"^(T\d+_R\d+)_?(.*?)(\.xlsx)?$", S.ann_name, flags=re.I)
        person = st.text_input("Tu nombre (para el nombre del fichero)", value=m.group(2) if m else "",
                               key="ann_person")
        if m:
            out_name = f"{m.group(1)}_{person.strip()}.xlsx"
        else:
            out_name = re.sub(r"\.xlsx$", "", S.ann_name, flags=re.I) + "_anotado.xlsx"
        st.download_button("Descargar Excel", data=at.export_bytes(S.ann_base, tweets), file_name=out_name,
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", use_container_width=True)
        st.caption("Descarga el Excel de vez en cuando: si recargas la página, se pierde el progreso.")
        if st.button("Cargar otro archivo", use_container_width=True):
            reset_session()
            rerun()

    st.title("📝 Anotar tweets")

    if cur > 0:
        summary_card(cur - 1)

    # ---- tarjeta actual ----
    seed(cur)
    k = keys_for(cur)
    t = tweets[cur]
    with st.container(border=True):
        tweet_box(t)
        st.write("")

        c1, c2 = st.columns(2)
        c1.radio("¿Relacionado al extranjero?", list(YES_NO), horizontal=True, index=None, key=k["foreign"])
        c2.radio("Nivel de seguridad", list(CONF), horizontal=True, index=None, key=k["conf"])

        st.radio("Clasificación", RATING_LABELS, horizontal=True, index=None, key=k["rating"])
        selected = RATING_TO_VALUE.get(S.get(k["rating"]))
        h1, h2 = st.columns([3, 1])
        if selected is None:
            h1.caption("Elige una clasificación para ver cuántas descripciones tiene.")
        else:
            h1.caption(f"**{VALUE_TO_RATING[selected]}** · {len(GUIDE[selected])} descripciones posibles")
        if h2.button("Ver guía completa", key=f"guide_{cur}"):
            if guide_dialog is not None:
                guide_dialog(selected)
            else:
                S.ann_show_guide = not S.get("ann_show_guide", False)
        if guide_dialog is None and S.get("ann_show_guide"):
            with st.expander("Guía de clasificación", expanded=True):
                render_guide(selected)

        r1, r2 = st.columns(2)
        r1.text_area("Razonamiento", key=k["reason"], height=100)
        r2.text_area("Comentarios", key=k["comments"], height=100)

        v1, v2 = st.columns([1, 2])
        v1.radio("¿Incluye visuales? (fotos, vídeos, GIFs…)", list(YES_NO), horizontal=True, index=None,
                 key=k["vis"])
        v2.text_input("Descripción de los visuales", key=k["visdesc"], disabled=S.get(k["vis"]) != "Sí",
                      placeholder="Describe la foto, el vídeo o el GIF")

        b1, b2 = st.columns(2)
        b1.button("← Anterior", on_click=goto, args=(cur - 1,), disabled=cur == 0, use_container_width=True)
        b2.button("Guardar y siguiente →", on_click=goto, args=(cur + 1,), disabled=cur >= total - 1,
                  type="primary", use_container_width=True)

    if cur < total - 1:
        summary_card(cur + 1)


# ---------------------------------------------------------------------------
if "ann_tweets" not in S:
    upload_screen()
else:
    annotate_screen()
