import html

import pandas as pd
import streamlit as st

import annotation_template as at
import consensus as cs
from i18n import tr

S = st.session_state

CHIP = {
    "ok": "background:#E3EFEE;color:#0F5C5C",
    "dif": "background:#F6D9A0;color:#6B3F00",
    "name": "background:#EEF1F5;color:#1B1F23",
}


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
    """Guarda en el tweet i lo que hay en sus widgets (solo los campos con diferencias)."""
    items = S.get("cs_items", [])
    if not (0 <= i < len(items)):
        return
    t = items[i]
    conflicts = cs.conflict_fields(t)
    if not any(K(i, f) in S for f in conflicts):          # ese tweet no está pintado
        return
    for f in conflicts:
        if f in ("foreign", "rating", "conf"):
            t["final"][f] = S.get(K(i, f))
        elif f == "visual":
            has = S.get(K(i, "visual")) == "Yes"
            t["final"]["visual"] = at.compose_visual(
                has,
                S.get(K(i, "visual", "_desc")) or ""
            )
        else:
            t["final"][f] = S.get(K(i, f)) or None


def seed(i):
    t = S.cs_items[i]
    for f in cs.conflict_fields(t):
        v = t["final"][f]
        if v is None:
            continue
        if f in ("foreign", "rating", "conf"):
            if K(i, f) not in S:
                S[K(i, f)] = v
        elif f == "visual":
            has, desc = at.parse_visual(v)
            if K(i, f) not in S and has is not None:
                S[K(i, f)] = "Yes" if has else "No"
            if K(i, f, "_desc") not in S and desc:
                S[K(i, f, "_desc")] = desc
        elif K(i, f) not in S:
            S[K(i, f)] = v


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
    has, desc = at.parse_visual(value)
    S[K(i, "visual")] = "Yes" if has else "No"
    S[K(i, "visual", "_desc")] = desc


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
    size = "13px" if field in cs.TEXT or field == "visual" else "14px"
    style = "background:#FFF1D6;color:#6B3F00;padding:2px 8px;border-radius:6px;" if odd else ""
    return f'<div style="display:inline-block;font-size:{size};{style}">{text}</div>'


def field_row(i, t, field, names):
    cols = st.columns([1.5] + [1.1] * len(names) + [3.6])
    cols[0].markdown(f"**{cs.LABELS[field]}**")
    conflict = t["status"][field] == "conflict"
    best = cs.plurality(t, field) if conflict else None
    best_key = cs.cmp_key(field, best[0]) if best else None

    for j, n in enumerate(names):
        if n not in t["respondents"]:
            cols[j + 1].markdown("—")
            continue

        if field in ("foreign", "conf", "visual"):
            value = cs.OPT[field].get(t["answers"][n][field],None)
        else:
            value = t["answers"][n][field]
        odd = conflict and (best_key is None or cs.cmp_key(field, value) != best_key)
        cols[j + 1].markdown(cell_html(field, value, odd), unsafe_allow_html=True)

    with cols[-1]:
        if not conflict:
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

        st.markdown(chip(tr("consenso.chip.diff"), "dif"), unsafe_allow_html=True)

        if field in ("foreign", "rating", "conf"):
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
                cs.LABELS[field],
                options,
                index=None,
                key=K(i, field),
                format_func=lambda value: option_label(field, value),
                placeholder=tr("consenso.choose"),
                label_visibility="collapsed"
            )

        elif field == "visual":
            if best:
                st.button(
                    tr("consenso.use_value",value=cs.display_value(field, best[0]), n=best[1], m=best[2]),
                    key=K(i, field, "_best"),
                    on_click=pick_visual,
                    args=(i, best[0])
                )

            st.selectbox(
                cs.LABELS[field],
                ["Yes", "No"],
                index=None,
                key=K(i, field),
                format_func=lambda value: (
                    tr("common.yes") if value == "Yes"
                    else tr("common.no")
                ),
                placeholder=tr("consenso.choose"),
                label_visibility="collapsed"
            )

            st.text_input(
                tr("consenso.visual_description"),
                key=K(i, field, "_desc"),
                disabled=S.get(K(i, field)) != "Yes",
                placeholder=tr("consenso.visual_placeholder"),
                label_visibility="collapsed"
            )

        else:
            widget = st.text_area if field == "reason" else st.text_input
            kwargs = {"height": 80} if field == "reason" else {}
            widget(cs.LABELS[field] + " final", key=K(i, field), placeholder=tr("consenso.text_placeholder"), label_visibility="collapsed", **kwargs)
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
        with st.container(height=380):
            for i, t in enumerate(items):
                state = cs.tweet_status(t)
                if (mode == tr("consenso.filter.pending") and state != "pending") or (mode == tr("consenso.filter.resolved") and state != "resolved"):
                    continue
                tag = (tr("consenso.tag.agree") if state == "agree" else tr("consenso.tag.resolved") if state == "resolved"
                       else tr("consenso.tag.pending", n=cs.pending_count(t)))
                icon = "●" if i == cur else "✓" if state != "pending" else "○"
                st.button(f"{icon} {t['num']} · {tag}", key=f"cs_jump_{i}", on_click=goto, args=(i,), use_container_width=True, type="primary" if i == cur else "secondary")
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

    head = st.columns([1.5] + [1.1] * len(names) + [3.6])
    head[0].markdown(tr("consenso.col.field"))
    for j, n in enumerate(names):
        head[j + 1].markdown(f"**{n}**")
    head[-1].markdown(tr("consenso.col.final"))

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
