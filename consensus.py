"""Consenso entre anotadores: lee N ficheros, compara campo a campo y exporta.

Funciona en local y en la web (stlite). Reutiliza annotation_template para leer los ficheros.
"""
import io
import os
import re
from collections import Counter

import annotation_template as at
from i18n import tr

# Orden de las filas en la pantalla
FIELDS = ["foreign", "rating", "conf", "visual_has", "visual_desc", "reason", "comments"]
SELECTION = ("foreign", "rating", "conf", "visual_has")
TEXT = ("reason", "comments")
# Orden de las columnas *_Consenso en el Excel (el de la plantilla: F, G, H, I, J, K)
EXPORT_ORDER = ["foreign", "rating", "reason", "conf", "visual_has", "visual_desc", "comments"]
_H = [h.strip() if h else h for h in at.HEADERS_ES]
HEADER_BY_FIELD = {"foreign": _H[5], "rating": _H[6], "reason": _H[7], "conf": _H[8], "visual_has": _H[9], "visual_desc": _H[10], "comments": _H[11]}

# Opciones de las listas desplegables: etiqueta -> valor guardado en el Excel
RATING_LABELS = ["−3", "−2", "−1", "0", "+1", "+2", "+3"]

OPTIONS = {
    "foreign": {"Sí": "Yes", "No": "No"},
    "rating": dict(zip(RATING_LABELS, at.RATING_VALUES)),
    "conf": {"Alto": "High", "Medio": "Medium", "Bajo": "Low"},
}

UNLOCKED = ("foreign", "comments")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def foreign_no(item):
    return item["final"].get("foreign") == "No"

def is_locked(item, field):
    return field not in UNLOCKED and foreign_no(item)

def effective_final(item, field):
    """Valor final que se exporta: vacío si el campo está bloqueado."""
    return None if is_locked(item, field) else item["final"].get(field)

def active_conflicts(item):
    conflicts = conflict_fields(item)
    if foreign_no(item):
        return [f for f in conflicts if f in UNLOCKED]
    return conflicts

def pending_count(item):
    return sum(1 for f in active_conflicts(item) if not is_filled(f, item["final"][f]))

def yn(v):
    if v is None:
        return None
    if v is True or str(v).strip().lower() in ("yes", "sí", "si", "true"):
        return "Yes"
    if v is False or str(v).strip().lower() in ("no", "false"):
        return "No"
    return None

def label_of(field, value):
    for label, v in OPTIONS[field].items():
        if v == value:
            return label
    return None

def is_editing(item, field):
    """La fila muestra widgets: hay conflicto o se ha pedido editar un acuerdo."""
    return item["status"][field] == "conflict" or bool(item["edit"].get(field))

def editable_fields(item):
    return [f for f in FIELDS if is_editing(item, f)]

def agreed_value(item, field):
    values = [item["answers"][n][field] for n in item["respondents"]]
    return next((v for v in values if v is not None), None)

def _visual_export(it):
    has = {"Yes": True, "No": False}.get(effective_final(it, "visual_has"))
    if has is None:
        return None
    return at.compose_visual(has, effective_final(it, "visual_desc") or "")
# ---------------------------------------------------------------------------
# Nombres de los ficheros: raíz común y anotadores
# ---------------------------------------------------------------------------
def split_names(filenames):
    """-> (raiz, [nombres], [avisos]). T1_R12_Pedro.xlsx -> raíz 'T1_R12', nombre 'Pedro'."""
    stems = [re.sub(r"\.xlsx$", "", f, flags=re.I) for f in filenames]
    matches = [re.match(r"^(T\d+_R\d+)[\s_-]*(.*)$", s, flags=re.I) for s in stems]
    warnings = []

    if all(matches):
        roots = {m.group(1).upper() for m in matches}
        root = matches[0].group(1)
        if len(roots) > 1:
            warnings.append("Los ficheros no comparten la misma raíz: " + ", ".join(sorted(roots)) + ".")
        names = [m.group(2).strip() or s for m, s in zip(matches, stems)]
    else:
        prefix = os.path.commonprefix(stems)
        root = prefix.rstrip("_ -")
        if not root:
            warnings.append("No se detecta una raíz común en los nombres de los ficheros.")
        names = [s[len(prefix):].strip("_ -") or s for s in stems]

    seen = Counter()
    unique = []
    for n in names:                                   # nombres repetidos: se numeran
        seen[n] += 1
        unique.append(n if seen[n] == 1 else f"{n} ({seen[n]})")
    return root or "", unique, warnings

# ---------------------------------------------------------------------------
# Lectura y comparación
# ---------------------------------------------------------------------------
def field_values(t):
    return {
        "foreign": t["foreign"],
        "rating": t["rating"],
        "conf": t["conf"],
        "visual_has": yn(t["visual_has"]),
        "visual_desc": t["visual_desc"],
        "reason": t["reason"] or None,
        "comments": t["comments"] or None,
    }

def cmp_key(field, value):
    if value is None:
        return ""
    text = " ".join(str(value).split())
    return text.casefold() if field in ("reason", "comments", "visual_has") else text

def has_answers(values):
    return any(v is not None for v in values.values())

def read_annotator_file(filename, data):
    """Lee un fichero de anotación. Lanza ValueError si no tiene ese formato."""
    ws = at.load_workbook(io.BytesIO(data)).active
    ok, cols = at.is_annotation_sheet(ws)
    if not ok:
        raise ValueError(f"{filename}: no tiene el formato de anotación (cabeceras de la plantilla).")
    return at.read_tweets(ws, cols)

def _num_sort(num):
    m = re.search(r"\d+", num or "")
    return int(m.group()) if m else 10 ** 9

def _compute(item):
    answers = item["answers"]
    item["respondents"] = [n for n, v in answers.items() if has_answers(v)]
    item["final"], item["status"] = {}, {}
    for field in FIELDS:
        values = {n: answers[n][field] for n in item["respondents"]}
        if len({cmp_key(field, v) for v in values.values()}) <= 1:
            item["status"][field] = "agree"
            item["final"][field] = next((v for v in values.values() if v is not None), None)
        else:
            item["status"][field] = "conflict"
            item["final"][field] = None

def build_consensus(annotators):
    """annotators: {nombre: [tweets leídos]} -> lista de tweets con acuerdo/conflicto por campo."""
    index, items = {}, []
    for name, tweets in annotators.items():
        for t in tweets:
            key = (t["num"].strip(), t["text"].strip())
            item = index.get(key)
            if item is None:
                item = {"num": t["num"], "text": t["text"], "url": t["url"], "user": t["user"],"answers": {}, "raw": {}, "ack": False, "edit": {}}
                index[key] = item
                items.append(item)
            item["answers"][name] = field_values(t)
            item["raw"][name] = t["raw"]
    items.sort(key=lambda x: _num_sort(x["num"]))
    for item in items:
        _compute(item)
    return items

def conflict_fields(item):
    return [f for f in FIELDS if item["status"][f] == "conflict"]

def is_filled(field, value):
    return value is not None and str(value).strip() != ""

def tweet_status(item):
    """'agree' | 'pending' | 'resolved'."""
    if not conflict_fields(item):
        return "agree"
    active = active_conflicts(item)
    selection_ok = all(is_filled(f, item["final"][f]) for f in active if f in SELECTION)
    text_ok = all(is_filled(f, item["final"][f]) or item["ack"] for f in active if f in TEXT)
    return "resolved" if selection_ok and text_ok else "pending"

def pending_count(item):
    return sum(1 for f in active_conflicts(item) if not is_filled(f, item["final"][f]))

def plurality(item, field):
    """Valor más repetido entre los anotadores: (valor, veces, respondieron) o None si hay empate."""
    values = [item["answers"][n][field] for n in item["respondents"]]
    counts = Counter(cmp_key(field, v) for v in values)
    if not counts:
        return None
    ranked = counts.most_common(2)
    if ranked[0][1] < 2 or (len(ranked) > 1 and ranked[1][1] == ranked[0][1]):
        return None
    best = next(v for v in values if cmp_key(field, v) == ranked[0][0])
    return best, ranked[0][1], len(values)

def summary(items):
    states = [tweet_status(i) for i in items]
    return {"total": len(items), "agree": states.count("agree"),
            "pending": states.count("pending"), "resolved": states.count("resolved")}

# ---------------------------------------------------------------------------
# Visualización
# ---------------------------------------------------------------------------
def display_value(field, value):
    if value is None or str(value).strip() == "":
        return "—"
    if field in ("foreign", "visual_has"):
        return tr("common.yes") if value == "Yes" else tr("common.no")
    if field == "conf":
        return tr(f"common.{str(value).lower()}")
    if field == "rating":
        return label_of("rating", value) or str(value)
    return str(value)

# ---------------------------------------------------------------------------
# Exportación: mismo formato que la pestaña Unir + columnas <original>_Consenso
# ---------------------------------------------------------------------------
def export_dataframe(items, names):
    import pandas as pd

    rows = []
    for it in items:
        row = {"Número de Indentificación": it["num"], "Contenido del Tweet ": it["text"]}
        for n in names:
            raw, ans = it["raw"].get(n), it["answers"].get(n)
            row[f"{n} Relevante"] = raw["foreign"] if raw else None
            row[f"{n} Clasificación"] = ans["rating"] if ans else None
            row[f"{n} Razonamiento"] = raw["reason"] if raw else None
            row[f"{n} Confianza"] = raw["conf"] if raw else None
            row[f"{n} Comentarios"] = raw["comments"] if raw else None
        rows.append(row)

    columns = ["Número de Indentificación", "Contenido del Tweet "]
    for n in names:
        columns += [f"{n} Relevante", f"{n} Clasificación", f"{n} Razonamiento", f"{n} Confianza", f"{n} Comentarios"]
    df = pd.DataFrame(rows, columns=columns)

    # Nota Final: misma lógica que la pestaña Unir
    # df["Nota Final"] = df[[f"{n} Clasificación" for n in names]].mode(axis=1)[0]
    # mask = (df[[f"{n} Relevante" for n in names]] == "No").all(axis=1)
    #df.loc[mask, "Nota Final"] = "No"

    for field in EXPORT_ORDER:
        if field == "visual":
            values = [at.clean_text(_visual_export(it)) for it in items]
        else:
            values = [at.clean_text(effective_final(it, field)) for it in items]
        df[f"{HEADER_BY_FIELD[field]}_Consenso"] = values
    return df


def export_bytes(items, names):
    buf = io.BytesIO()
    export_dataframe(items, names).to_excel(buf, index=False)
    return buf.getvalue()
