import html
import re
from i18n import tr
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

def is_done(t):
    if t["foreign"] is None:
        return False
    return t["foreign"] == tr("common.no") or (t["rating"] is not None and t["conf"] is not None)

def summary_text(t):
    if not is_done(t):
        return tr("anotar.pending")
    parts = [YES_NO_LABEL.get(t["foreign"], "")]
    if t["rating"] is not None:
        parts.append(VALUE_TO_RATING[t["rating"]])
    if t["conf"] is not None:
        parts.append(CONF_LABEL[t["conf"]])
    return "✓ " + " · ".join(parts)

def keys_for(i):
    return {k: f"{k}_{i}" for k in ("foreign", "rating", "conf", "reason", "comments", "vis", "visdesc")}

def foreign_changed(i):
    k = keys_for(i)

    if S.get(k["foreign"]) == "No":
        S[k["rating"]] = None
        S[k["conf"]] = None

        S.ann_tweets[i]["rating"] = None
        S.ann_tweets[i]["conf"] = None

def sync(i):
    if not (0 <= i < len(S.get("ann_tweets", []))):
        return

    k = keys_for(i)

    if k["foreign"] not in S:
        return

    t = S.ann_tweets[i]

    raw_rating = S.get(k["rating"])
    converted_rating = RATING_TO_VALUE.get(raw_rating)
    t["foreign"] = S.get(k["foreign"])
    t["rating"] = converted_rating
    t["conf"] = S.get(k["conf"])
    t["reason"] = S.get(k["reason"]) or ""
    t["comments"] = S.get(k["comments"]) or ""

    vis = S.get(k["vis"])
    t["visual_has"] = True if vis == "Yes" else False if vis == "No" else None
    t["visual_desc"] = S.get(k["visdesc"]) or ""

def seed(i):
    """Carga en los widgets del tweet i lo que ya está guardado."""
    t, k = S.ann_tweets[i], keys_for(i)

    values = {
        k["foreign"]: t["foreign"],
        k["rating"]: VALUE_TO_RATING.get(t["rating"]),
        k["conf"]: t["conf"],
        k["reason"]: t["reason"] or None,
        k["comments"]: t["comments"] or None,
        k["vis"]: "Yes" if t["visual_has"] is True else "No" if t["visual_has"] is False else None,
        k["visdesc"]: t["visual_desc"] or None,
    }

    for key, value in values.items():
        if key not in S and value is not None:
            S[key] = value

def goto(j):
    sync(S.ann_cur)
    S.ann_cur = max(0, min(j, len(S.ann_tweets) - 1))

def reset_session():
    for key in [k for k in S.keys() if k.startswith(("ann_", "foreign_", "rating_", "conf_", "reason_","comments_", "vis_", "visdesc_"))]:
        del S[key]

def render_guide(selected):
    st.caption(tr("anotar.guide.caption"))
    left, right = st.columns(2)
    for column, values in ((left, ["-3", "-2", "-1"]), (right, ["0", "1", "2", "3"])):
        with column:
            for v in values:
                items = tr(GUIDE.get(v, [])).split("\n")
                box = st.container(border=True) if v == selected else st.container()
                with box:
                    mark = tr("anotar.guide.selected") if v == selected else ""
                    st.markdown(tr("anotar.guide.group", rating=VALUE_TO_RATING[v],n=len(items), selected=mark))
                    st.markdown("\n".join(f"- {d}" for d in items))


_dialog = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
guide_dialog = None
if _dialog is not None:
    try:
        @_dialog(tr("anotar.guide.title"), width="large")
        def guide_dialog(selected):
            render_guide(selected)
    except TypeError:
        @_dialog(tr("anotar.guide.title"))
        def guide_dialog(selected):
            render_guide(selected)


# ---------------------------------------------------------------------------
# Pantalla 1: subir el archivo
# ---------------------------------------------------------------------------
def upload_screen():
    st.title(tr("anotar.title"))
    st.write(tr("anotar.upload.intro"))
    up = st.file_uploader(
        tr("anotar.upload.label"),
        type=["xlsx"],
        help=tr("anotar.upload.help")
    )
    if not up:
        st.info(tr("anotar.upload.prompt"))
        return

    try:
        base, tweets, kind = at.load_any(up.getvalue())
    except Exception as e:
        st.error(tr("anotar.upload.error",error=e))
        return

    if not tweets:
        st.warning(tr("anotar.upload.empty"))
        return

    done = sum(is_done(t) for t in tweets)
    origin = (tr("anotar.upload.kind_template") if kind == "plantilla"
              else tr("anotar.upload.kind_scraping"))
    st.success(tr("anotar.upload.read", name=up.name, n=len(tweets), done=done))
    st.caption(tr("anotar.upload.columns", kind=origin))

    keep = st.checkbox(tr("anotar.upload.keep"), value=True)

    if st.button(tr("anotar.upload.start"), type="primary"):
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
    link = f'<a href="{html.escape(url, quote=True)}" target="_blank">{tr("anotar.view_on_x")}</a>' if url else ""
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
    sync(S.ann_cur)
    cur = S.ann_cur
    done = sum(is_done(t) for t in tweets)

    # ---- barra lateral: saltar entre tweets ----
    with st.sidebar:
        st.markdown(f"**{S.ann_name}**")
        st.progress(done / total if total else 0.0)
        st.caption(tr("anotar.sidebar.progress",done=done, total=total))
        mode = st.radio(tr("anotar.filter.label"), [tr("anotar.filter.all"), tr("anotar.filter.pending"), tr("anotar.filter.done")], horizontal=True, key="ann_filter")
        with st.container(height=380):
            for i, t in enumerate(tweets):
                finished = is_done(t)
                if (mode == tr("anotar.filter.pending") and finished) or (mode == tr("anotar.filter.done") and not finished):
                    continue
                icon = "●" if i == cur else "✓" if finished else "○"
                st.button(f"{icon} {t['num']} · @{t['user']}", key=f"jump_{i}", on_click=goto, args=(i,),
                          use_container_width=True, type="primary" if i == cur else "secondary")
        st.divider()

        m = re.match(r"^(T\d+_R\d+)_?(.*?)(\.xlsx)?$", S.ann_name, flags=re.I)
        person = st.text_input(tr("anotar.person"), value=m.group(2) if m else "",key="ann_person")
        if m:
            out_name = f"{m.group(1)}_{person.strip()}.xlsx"
        else:
            out_name = re.sub(r"\.xlsx$", "", S.ann_name, flags=re.I) + "_anotado.xlsx"
        st.download_button(tr("anotar.download"), data=at.export_bytes(S.ann_base, tweets), file_name=out_name,
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", use_container_width=True)
        st.caption(tr("anotar.download_hint"))
        if st.button(tr("anotar.load_other"), use_container_width=True):
            reset_session()
            rerun()

    st.title(tr("anotar.title"))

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
        c1.radio(tr("anotar.foreign"), ["Yes", "No"], format_func=lambda v: tr(f"common.{v.lower()}"),horizontal=True, index=None, key=k["foreign"],on_change=foreign_changed,args=(cur,))

        c2.radio(tr("anotar.conf"), ["High", "Medium", "Low"], format_func=lambda v: tr(f"common.{v.lower()}"), horizontal=True, index=None, key=k["conf"])

        st.radio(tr("anotar.rating"), RATING_LABELS, horizontal=True, index=None, key=k["rating"])
        selected = RATING_TO_VALUE.get(S.get(k["rating"]))
        h1, h2 = st.columns([3, 1])
        if selected is None:
            h1.caption(tr("anotar.rating_hint_none"))
        else:
            h1.caption(tr("anotar.rating_hint", rating=VALUE_TO_RATING[selected], n=len(GUIDE[selected])))
        if h2.button(tr("anotar.guide_button"), key=f"guide_{cur}"):
            if guide_dialog is not None:
                guide_dialog(selected)
            else:
                S.ann_show_guide = not S.get("ann_show_guide", False)
        if guide_dialog is None and S.get("ann_show_guide"):
            with st.expander(tr("anotar.guide.title"), expanded=True):
                render_guide(selected)

        r1, r2 = st.columns(2)
        r1.text_area(tr("anotar.reason"), key=k["reason"], height=100)
        r2.text_area(tr("anotar.comments"), key=k["comments"], height=100)

        v1, v2 = st.columns([1, 2])
        v1.radio(tr("anotar.visual"), ["Yes", "No"], format_func=lambda v: tr(f"common.{v.lower()}"), horizontal=True, index=None, key=k["vis"])
        v2.text_input(tr("anotar.visual_desc"), key=k["visdesc"], disabled=S.get(k["vis"]) != tr("common.yes"), placeholder=tr("anotar.visual_placeholder"))

        b1, b2 = st.columns(2)
        b1.button(tr("common.prev"), on_click=goto, args=(cur - 1,), disabled=cur == 0, use_container_width=True)
        b2.button(tr("anotar.next"), on_click=goto, args=(cur + 1,), disabled=cur >= total - 1,
                  type="primary", use_container_width=True)

    if cur < total - 1:
        summary_card(cur + 1)


# ---------------------------------------------------------------------------
if "ann_tweets" not in S:
    upload_screen()
else:
    annotate_screen()
