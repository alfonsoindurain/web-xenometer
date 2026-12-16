import html

import pandas as pd
import streamlit as st

import consensus as cs
from i18n import tr, BG, BORDER

S = st.session_state

CHIP = {
    "ok": "background:#E3EFEE;color:#0F5C5C",
    "dif": "background:#F6D9A0;color:#6B3F00",
    "name": "background:#EEF1F5;color:#1B1F23",
}

LABELS = {
    "foreign": tr("consenso.field.foreign"),
    "rating": tr("consenso.field.rating"),
    "conf": tr("consenso.field.conf"),
    "visual_has": tr("consenso.field.visual"),
    "visual_desc": tr("consenso.field.visual_desc"),
    "reason": tr("consenso.field.reason"),
    "comments": tr("consenso.field.comments"),
}

OPT = {
    "foreign":{"Yes":tr("common.yes"), "No":tr("common.no")},
    "conf":{"High":tr("common.high"), "Medium":tr("common.medium"), "Low":tr("common.low")},
    "visual_has":{"Yes":tr("common.yes"), "No":tr("common.no")}
}

def help_icon(text):
    return (
        f'<div title="{html.escape(text, quote=True)}" '
        'style="display:flex;align-items:center;justify-content:center;'
        'width:18px;height:18px;margin:0;border-radius:50%;'
        'background:#EEF1F5;color:#5B6470;font-size:12px;font-weight:600;'
        'cursor:help;transform:translateY(-7px)">?</div>'
    )

def rerun():
    (getattr(st, "rerun", None) or st.experimental_rerun)()


def chip(text, kind):
    return (f'<div style="display:inline-block;{CHIP[kind]};padding:2px 10px;border-radius:12px;'
            f'font-size:12px">{html.escape(text)}</div>')


def K(i, field, part=""):
    return f"cs_{i}_{field}{part}"

def option_label(field, value):
    """Devuelve la etiqueta visible según el idioma, sin alterar el valor interno."""
    if field in ("foreign","visual"):
        return tr("common.yes") if value == "Yes" else tr("common.no")

    if field == "conf":
        return {
            "High": tr("common.high"),
            "Medium": tr("common.medium"),
            "Low": tr("common.low"),
        }.get(value, value)

    return cs.label_of(field, value) or str(value)


# ---------------------------------------------------------------------------
# Estado: copiar valores entre los widgets y los tweets
# ---------------------------------------------------------------------------

def sync(i):
    items = S.get("cs_items", [])
    if not (0 <= i < len(items)):
        return
    t = items[i]
    for f in cs.editable_fields(t):
        if K(i, f) not in S:
            continue
        v = S[K(i, f)]
        t["final"][f] = v if f in ("foreign", "rating", "conf", "visual_has") else (v or None)


def seed(i):
    t = S.cs_items[i]
    for f in cs.FIELDS:
        if t["status"][f] == "agree":
            S[K(i, f, "_edit")] = bool(t["edit"].get(f))   # el checkbox refleja el estado guardado
    for f in cs.editable_fields(t):
        v = t["final"][f]
        if v is not None:
            S[K(i, f)] = v

def toggle_edit(i, field):
    t = S.cs_items[i]
    on = bool(S[K(i, field, "_edit")])
    t["edit"][field] = on
    if not on:
        t["final"][field] = cs.agreed_value(t, field)   # vuelve al valor acordado

def goto(j):
    sync(S.cs_cur)
    S.cs_cur = max(0, min(j, len(S.cs_items) - 1))

def resolve_next():
    sync(S.cs_cur)
    S.cs_items[S.cs_cur]["ack"] = True
    goto(S.cs_cur + 1)

def pick_value(key, label):
    S[key] = label

def pick_text(key, text):
    S[key] = text

def pick_visual(i, value):
    S[K(i, "visual_has")] = value 

def reset_session():
    for key in [k for k in S.keys() if k.startswith("cs_")]:
        del S[key]

# ---------------------------------------------------------------------------
# Pantalla 1: subir los ficheros
# ---------------------------------------------------------------------------
def upload_screen():
    st.title(tr("consenso.title"))
    st.write(tr("consenso.upload.intro"))
    files = st.file_uploader(tr("consenso.upload.label"), type=["xlsx"], accept_multiple_files=True)
    if not files:
        st.info(tr("consenso.upload.prompt"))
        return
    if len(files) < 2:
        st.warning(tr("consenso.upload.min"))
        return

    root, names, warnings = cs.split_names([f.name for f in files])
    annotators, errors = {}, []
    for name, f in zip(names, files):
        try:
            annotators[name] = cs.read_annotator_file(f.name, f.getvalue())
        except Exception as e:
            errors.append(str(e))
    if errors:
        st.error("\n\n".join(errors))
        return

    table = pd.DataFrame([
        {tr("consenso.col.file"): f.name, tr("consenso.col.annotator"): n, tr("consenso.col.tweets"): len(annotators[n]),
         tr("consenso.col.annotated"): sum(cs.has_answers(cs.field_values(t)) for t in annotators[n])}
        for n, f in zip(names, files)
    ])
    st.dataframe(table, use_container_width=True, hide_index=True)

    items = cs.build_consensus(annotators)
    summary = cs.summary(items)
    partial = sum(1 for i in items if len(i["answers"]) < len(names))

    st.success(
        tr("consenso.upload.summary", root=root or '—', annotators=len(names), total=summary['total'], agree=summary['agree'], pending=summary['pending'])
    )
    for w in warnings:
        st.warning(w)
    if partial:
        st.warning(tr("consenso.warn.partial",n=partial))

    if st.button(tr("consenso.upload.start"), type="primary"):
        first = next((i for i, t in enumerate(items) if cs.tweet_status(t) == "pending"), 0)
        S.cs_items, S.cs_names, S.cs_root, S.cs_cur = items, names, root, first
        rerun()


# ---------------------------------------------------------------------------
# Pantalla 2: la matriz por tweet
# ---------------------------------------------------------------------------
def tweet_box(t):
    url = t["url"] if t["url"].startswith("http") else ""
    link = f'<a href="{html.escape(url, quote=True)}" target="_blank">Ver en X</a>' if url else ""
    text = html.escape(t["text"]).replace("\n", "<br>")
    st.markdown(
        '<div style="background:#E8F0FA;border:1px solid #B9CDE8;border-radius:10px;padding:14px 18px;color:#14233A">'
        '<div style="display:flex;justify-content:space-between;font-size:13px;color:#2D4A70;margin-bottom:8px">'
        f'<span><b>{html.escape(t["num"])}</b> · @{html.escape(t["user"])}</span>{link}</div>'
        f'<div style="font-size:16px;line-height:1.5">{text}</div></div>',
        unsafe_allow_html=True,
    )


def cell_html(field, value, odd):
    text = html.escape(cs.display_value(field, value)).replace("\n", "<br>")
    size = "13px" if field in cs.TEXT or field == "visual_ha" else "14px"
    style = "background:#FFF1D6;color:#6B3F00;padding:2px 8px;border-radius:6px;" if odd else ""
    return f'<div style="display:inline-block;font-size:{size};{style}">{text}</div>'


def field_row(i, t, field, names):
    cols = st.columns([1.5] + [1.1] * len(names) + [3.6, 0.7])
    cols[0].markdown(f"**{LABELS[field]}**")
    conflict = t["status"][field] == "conflict"
    editing = cs.is_editing(t, field)
    best = cs.plurality(t, field) if conflict else None
    best_key = cs.cmp_key(field, best[0]) if best else None

    for j, n in enumerate(names):
        if n not in t["respondents"]:
            cols[j + 1].markdown("—")
            continue
        value = t["answers"][n][field]
        odd = conflict and (best_key is None or cs.cmp_key(field, value) != best_key)
        cols[j + 1].markdown(cell_html(field, value, odd), unsafe_allow_html=True)

    if not conflict and not cs.is_locked(t, field):
        c_chk, c_help, _ = cols[-1].columns([1, 1, 4], vertical_alignment="center", gap="small")
        c_chk.checkbox(
            tr("consenso.edit"),
            key=K(i, field, "_edit"),
            on_change=toggle_edit,
            args=(i, field),
            label_visibility="collapsed",
        )
        c_help.markdown(help_icon(tr("consenso.edit_help")), unsafe_allow_html=True)

    with cols[-2]:
        if cs.is_locked(t, field):
            st.markdown(
                '<div style="background:#EEF1F5;color:#5B6470;padding:6px 10px;'
                'border-radius:8px;font-size:13px">— '
                f'{tr("consenso.locked")}</div>',
                unsafe_allow_html=True,
            )
            return
        if not editing:
            value = t["final"][field]
            if value is None:
                st.markdown("—")
            else:
                label = html.escape(cs.display_value(field, value)).replace("\n", "<br>")
                st.markdown(
                    f'<div style="background:#E3EFEE;color:#0F5C5C;padding:6px 10px;border-radius:8px;font-size:14px">'
                    f'<b>{label}</b> · {tr("consenso.chip.agree",k=len(t["respondents"]), n=len(names))}</div>',
                    unsafe_allow_html=True,
                )
            return

        if conflict:
            st.markdown(chip(tr("consenso.chip.diff"), "dif"), unsafe_allow_html=True)
        else:
            st.markdown(chip(tr("consenso.chip.edit"), "name"), unsafe_allow_html=True)

        st.markdown(chip(tr("consenso.chip.diff"), "dif"), unsafe_allow_html=True)

        if field in ("foreign", "conf"):
            if best:
                label = option_label(field, best[0])
                st.button(
                    f"{tr('consenso.use_value', value=label, n=best[1], m=best[2])}",
                    key=K(i, field, "_best"),
                    on_click=pick_value,
                    args=(K(i, field), best[0])
                )

            options = list(cs.OPTIONS[field].values())

            st.selectbox(
                LABELS[field],
                options,
                index=None,
                key=K(i, field),
                format_func=lambda v: tr(f"common.{v.lower()}"),
                placeholder=tr("consenso.choose"),
                label_visibility="collapsed"
            )

        elif field == "rating":
            if best:
                label = option_label(field, best[0])
                st.button(
                    f"{tr('consenso.use_value', value=label, n=best[1], m=best[2])}",
                    key=K(i, field, "_best"),
                    on_click=pick_value,
                    args=(K(i, field), best[0])
                )

            options = list(cs.OPTIONS[field].values())

            st.selectbox(
                LABELS[field],
                options,
                index=None,
                key=K(i, field),
                placeholder=tr("consenso.choose"),
                label_visibility="collapsed"
            )

        elif field == "visual_has":
            if best:
                st.button(
                    tr("consenso.use_value",value=cs.display_value(field, best[0]), n=best[1], m=best[2]),
                    key=K(i, field, "_best"),
                    on_click=pick_visual,
                    args=(i, best[0])
                )

            st.selectbox(
                LABELS[field],
                options=["Yes", "No"],
                index=None,
                key=K(i, field),
                format_func=lambda value: (
                    tr("common.yes") if value == "Yes"
                    else tr("common.no")
                ),
                placeholder=tr("consenso.choose"),
                label_visibility="collapsed"
            )

        else:
            widget = st.text_area if field == "reason" else st.text_input
            kwargs = {"height": 80} if field == "reason" else {}
            widget(LABELS[field] + " final", key=K(i, field), placeholder=tr("consenso.text_placeholder"), label_visibility="collapsed", **kwargs)
            authors = [(j, n) for j, n in enumerate(names)
                       if n in t["respondents"] and t["answers"][n][field]]
            if authors:
                bcols = st.columns(len(authors))
                for col, (j, n) in zip(bcols, authors):
                    col.button(n, key=K(i, field, f"_pick{j}"), on_click=pick_text,
                               args=(K(i, field), t["answers"][n][field]), help=tr("consenso.use_text", name=n),
                               use_container_width=True)


def review_screen():
    items, names = S.cs_items, S.cs_names
    total = len(items)
    sync(S.cs_cur)
    cur = S.cs_cur
    stats = cs.summary(items)

    # ---- barra lateral ----
    with st.sidebar:
        st.markdown(tr("consenso.sidebar.title", root=S.cs_root or 'ficheros'))
        st.progress((stats["agree"] + stats["resolved"]) / total if total else 0.0)
        st.caption(tr("consenso.sidebar.stats", agree=stats['agree'], pending=stats['pending'], resolved=stats['resolved']))
        mode = st.radio(tr("consenso.filter.label"), [tr("consenso.filter.all"), tr("consenso.filter.pending"), tr("consenso.filter.resolved")], horizontal=True, key="cs_filter")
        with st.container(height=300):
            css = []
            for i, t in enumerate(items):
                state = cs.tweet_status(t)
                if (mode == tr("consenso.filter.pending") and state != "pending") or (mode == tr("consenso.filter.resolved") and state != "resolved"):
                    continue
                tag = (tr("consenso.tag.agree") if state == "agree" else tr("consenso.tag.resolved") if state == "resolved"
                       else tr("consenso.tag.pending", n=cs.pending_count(t)))
                icon = "●" if i == cur else "✓" if state != "pending" else "○"
                st.button(f"{icon} {t['num']} · {tag}", key=f"cs_jump_{i}", on_click=goto, args=(i,), use_container_width=True, type="primary" if i == cur else "secondary")

                if i != cur:
                    state = "done" if state in ("resolved", "agree") else "pending"
                    css.append(f".st-key-cs_jump_{i} button{{background:{BG[state]};"
                                            f"border-color:{BORDER[state]};color:#1B1F23}}")

        st.markdown("<style>" + "".join(css) + "</style>", unsafe_allow_html=True)
        st.divider()
        out_name = f"{S.cs_root + ' ' if S.cs_root else ''}merged_output_Consenso.xlsx"
        st.download_button(tr("consenso.download"), data=cs.export_bytes(items, names), file_name=out_name, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", use_container_width=True)
        st.caption(tr("consenso.download_hint"))
        if st.button(tr("consenso.load_other"), use_container_width=True):
            reset_session()
            rerun()

    # ---- cabecera ----
    st.title(tr("consenso.title"))
    st.markdown(
        tr("consenso.annotators") + " ".join(chip(n, "name") for n in names)
        + f' <span style="font-size:13px;color:#5B6470">· {tr("consenso.root_label",root=html.escape(S.cs_root or "—"))}</span>',
        unsafe_allow_html=True,
    )

    # ---- tweet actual ----
    seed(cur)
    t = items[cur]
    tweet_box(t)
    state = cs.tweet_status(t)
    st.caption({"agree": tr("consenso.state.agree"),
                "pending": tr("consenso.state.pending",n=cs.pending_count(t)),
                "resolved": tr("consenso.state.resolved")}[state])

    head = st.columns([1.5] + [1.1] * len(names) + [3.6, 0.7])
    head[0].markdown(tr("consenso.col.field"))
    for j, n in enumerate(names):
        head[j + 1].markdown(f"**{n}**")
    head[-2].markdown(tr("consenso.col.final"))
    head[-1].markdown(tr("consenso.col.edit"))

    for field in cs.FIELDS:
        with st.container(border=True):
            field_row(cur, t, field, names)

    b1, b2 = st.columns(2)
    b1.button(tr("common.prev"), on_click=goto, args=(cur - 1,), disabled=cur == 0, use_container_width=True)
    b2.button(tr("consenso.resolve_next"), on_click=resolve_next, type="primary", use_container_width=True)


# ---------------------------------------------------------------------------
if "cs_items" not in S:
    upload_screen()
else:
    review_screen()
