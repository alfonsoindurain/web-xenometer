"""Plantilla de anotación (formato T<equipo>_R<ronda>_<nombre>.xlsx) y utilidades.

Las cabeceras, anchuras y la guía de clasificación se han tomado del Excel de ejemplo.
Funciona en local y en la web (stlite): solo usa openpyxl y, de forma perezosa, pandas.
"""
import io
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.worksheet.datavalidation import DataValidation
from i18n import tr

HEADERS_ES = ['Número de Indentificación',
 'Contenido del Tweet ',
 'Contenido Completo ',
 'Usuario',
 None,
 'Relacionado al extranjero?',
 'Clasificación ',
 'Razonamiento ',
 'Nivel de Seguridad ',
 'Incluye visuales?',
 'Descripción de los visuales',
 'Comentarios',
 None,
 None]
HEADERS_EN = ['Tweet Number',
 'Tweet Content',
 'Full Content (incl. hashtags, etc)',
 'Profile ',
 None,
 'Foreigner Related?',
 'Rating',
 'Reason',
 'Confidence',
 'Additional visual media?',
 'Additional visual media description',
 None,
 'Razonamientos (Opciones)']

# Guía de clasificación (columna M de la plantilla): "<valor> (<descripción>)"
GUIDE_OPTIONS = {
    "-3":"guide.-3",
    "-2":"guide.-2",
    "-1":"guide.-1",
    "0":"guide.0",
    "1":"guide.1",
    "2":"guide.2",
    "3":"guide.3",
}

COL_WIDTHS = {'A': 10.86,
 'B': 49.0,
 'C': 27.14,
 'D': 20.29,
 'E': 10.86,
 'F': 16.57,
 'G': 18.14,
 'H': 20.71,
 'I': 18.71,
 'J': 22.29,
 'K': 21.29,
 'L': 10.86}
FONT_NAME = 'Aptos Narrow'

# ---------------------------------------------------------------------------
# Guía de clasificación
# ---------------------------------------------------------------------------
_GUIDE_RE = re.compile(r"^\s*([+-]?\d)\s*((?:\(.*?\)\s*)+)$", re.S)
RATING_VALUES = ["-3", "-2", "-1", "0", "1", "2", "3"]


def guide_by_rating():
    guide = {v: str(GUIDE_OPTIONS[v]) for v in RATING_VALUES}
    return guide


# ---------------------------------------------------------------------------
# Conversión de valores (archivo <-> interfaz)
# ---------------------------------------------------------------------------
_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(value):
    if value is None or (isinstance(value, float) and value != value):   # None o NaN
        return None
    value = _ILLEGAL.sub("", str(value))
    return value if value.strip() else None


def parse_yes_no(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in ("yes", "sí", "si", "y", "true"):
        return "Yes"
    if v in ("no", "n", "false"):
        return "No"
    return None


def parse_rating(value):
    if value is None:
        return None
    try:
        n = int(float(str(value).strip().replace("−", "-").replace("+", "")))
    except ValueError:
        return None
    return str(n) if -3 <= n <= 3 else None


def parse_conf(value):
    v = (str(value).strip().lower() if value is not None else "")
    return {"high": "High", "alto": "High", "medium": "Medium", "medio": "Medium",
            "low": "Low", "bajo": "Low"}.get(v)


def parse_visual(value):
    """Normaliza valores de Visual procedentes de Excel."""
    if value is None:
        return None, ""

    # Excel puede almacenar valores booleanos reales
    if isinstance(value, bool):
        return value, ""

    text = str(value).strip()
    if not text:
        return None, ""

    low = text.lower()

    if low in ("true", "1"):
        return True, ""

    if low in ("false", "0"):
        return False, ""

    if low.startswith("no"):
        return False, ""

    if low.startswith(("yes", "sí", "si")):
        rest = re.sub(r"^(yes|sí|si)\s*", "", text, flags=re.I)
        rest = rest.strip(" :-")

        if rest.startswith("(") and rest.endswith(")"):
            rest = rest[1:-1]

        return True, rest.strip()

    return None, text


def compose_visual(has, desc):
    if has is None:
        return None
    if has is False:
        return "No"
    desc = (desc or "").strip()
    return f"Yes: {desc}" if desc else "Yes"


# ---------------------------------------------------------------------------
# Localizar columnas en una hoja con el formato de la plantilla
# ---------------------------------------------------------------------------
_COLUMN_KEYS = [
    ("num", "número de identificación"),
    ("text", "contenido del tweet"),
    ("url", "contenido completo"),
    ("user", "usuario"),
    ("foreign", "relacionado al extranjero"),
    ("rating", "clasificación"),
    ("reason", "razonamiento"),
    ("conf", "nivel de seguridad"),
    ("visual_has", "incluye visuales"),
    ("visual_desc", "descripción de los visuales"),
    ("comments", "comentarios"),
]
REQUIRED = ["num", "text", "url", "user", "foreign", "rating", "conf"]


def locate_columns(ws):
    cols = {}
    for c in range(1, ws.max_column + 1):
        head = ws.cell(1, c).value
        if not head:
            continue
        head = str(head).strip().lower()
        for key, prefix in _COLUMN_KEYS:
            print(head)
            print(prefix)
            print(key)
            print(head.startswith(prefix))
            if key not in cols and head.startswith(prefix):
                cols[key] = c
    return cols


def is_annotation_sheet(ws):
    cols = locate_columns(ws)
    return all(k in cols for k in REQUIRED), cols


def read_tweets(ws, cols):
    tweets = []
    for r in range(3, ws.max_row + 1):          # filas 1-2: cabeceras (ES / EN)
        get = lambda k: ws.cell(r, cols[k]).value if k in cols else None
        if get("num") in (None, "") and get("text") in (None, ""):
            continue
        has = parse_yes_no(get("visual"))
        desc = clean_text(get("visual_desc")) or ""
        t = {
            "row": r,
            "num": str(get("num") or ""),
            "text": str(get("text") or ""),
            "url": str(get("url") or ""),
            "user": str(get("user") or ""),
            "foreign": parse_yes_no(get("foreign")),
            "rating": parse_rating(get("rating")),
            "reason": clean_text(get("reason")) or "",
            "conf": parse_conf(get("conf")),
            "visual_has": has,
            "visual_desc": desc,
            "comments": clean_text(get("comments")) or "",
            "raw": {k: get(k) for k in ("foreign", "rating", "reason", "conf", "visual", "comments")},
        }
        t["orig"] = editable_values(t)          # para no tocar celdas que no se editan
        tweets.append(t)
    return tweets


def editable_values(t):
    return {k: t[k] for k in ("foreign", "rating", "reason", "conf", "visual_has", "visual_desc", "comments")}


# ---------------------------------------------------------------------------
# Construcción de la plantilla desde el Excel del scraping
# ---------------------------------------------------------------------------
def build_from_scraping(df):
    """Crea un libro con la estructura de la plantilla (A-D rellenas, F-K en blanco)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Team 1 Sheet"
    bold = Font(name=FONT_NAME, size=12, bold=True)
    body = Font(name=FONT_NAME, size=12)
    for c, (es, en) in enumerate(zip(HEADERS_ES, HEADERS_EN), start=1):
        for r, value in ((1, es), (2, en)):
            if value is not None:
                ws.cell(r, c, value).font = bold
    ws.cell(2, 13, HEADERS_EN[12]).font = bold
    n = len(df)
    for i, (_, row) in enumerate(df.iterrows(), start=1):
        r = i + 2
        values = [f"#{i}", clean_text(row["Text"]), clean_text(row["URL"]), clean_text(row["User"])]
        for c, v in enumerate(values, start=1):
            cell = ws.cell(r, c, v)
            cell.font = Font(name=FONT_NAME, size=11 if c == 2 else 12)
            if isinstance(v, str) and v.startswith("="):
                cell.data_type = "s"                      # un tweet que empieza por "=" no es una fórmula
    for r, opt in enumerate(GUIDE_OPTIONS, start=3): 
        ws.cell(r, 13, opt).font = body

    for col, width in COL_WIDTHS.items():
        ws.column_dimensions[col].width = width
    last = max(n + 2, 3)
    for formula, col in (('"Yes,No"', "F"), ('"-3,-2,-1,0,1,2,3"', "G"), ('"High,Medium,Low"', "I")):
        dv = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True)
        dv.add(f"{col}3:{col}{last}")
        ws.add_data_validation(dv)
    ws.freeze_panes = "C3"
    ws.auto_filter.ref = f"F1:K{last}"
    ws.sheet_view.zoomScale = 60
    return wb


def workbook_bytes(wb):
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Entrada / salida
# ---------------------------------------------------------------------------
SCRAPING_COLUMNS = ["Contenido del Tweet", "Contenido Completo", "Usuario"]


def load_any(data: bytes):
    """Lee un .xlsx. Devuelve (bytes_del_libro_base, tweets, tipo).

    tipo = 'plantilla'  : ya tiene el formato de anotación (se conserva tal cual).
    tipo = 'scraping'   : Excel de resultados (Tweet_Id, Text, URL, User...): se crea la plantilla."""
    wb = load_workbook(io.BytesIO(data))
    ws = wb.active
    ok, cols = is_annotation_sheet(ws)
    if ok:
        return data, read_tweets(ws, cols), "plantilla"

    import pandas as pd
    df = pd.read_excel(io.BytesIO(data))
    missing = [c for c in SCRAPING_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            "No reconozco el formato. Se esperaba el Excel de anotación (columnas «Número de "
            "Indentificación», «Contenido del Tweet», «Contenido Completo», «Usuario», "
            "«Relacionado al extranjero?»...) o el del scraping (columnas Text, URL, User). "
            f"Faltan: {', '.join(missing)}."
        )
    wb_new = build_from_scraping(df)
    base = workbook_bytes(wb_new)
    ws_new = load_workbook(io.BytesIO(base)).active
    return base, read_tweets(ws_new, locate_columns(ws_new)), "scraping"


def export_bytes(base_bytes, tweets):
    """Escribe las anotaciones en una copia del libro base y devuelve el .xlsx."""
    wb = load_workbook(io.BytesIO(base_bytes))
    ws = wb.active
    cols = locate_columns(ws)
    for t in tweets:
        cur, orig, r = editable_values(t), t["orig"], t["row"]
        print(cols)  
        def put(key, value):
            if key in cols:
                ws.cell(r, cols[key]).value = value
        if cur["foreign"] != orig["foreign"]:
            put("foreign", cur["foreign"])
        if cur["rating"] != orig["rating"]:
            put("rating", cur["rating"])
        if cur["reason"] != orig["reason"]:
            put("reason", clean_text(cur["reason"]))
        if cur["conf"] != orig["conf"]:
            put("conf", cur["conf"])
        if cur["visual_has"] != orig["visual_has"]:
            put("visual_has", cur["visual_has"])
        if cur["visual_desc"] != orig["visual_desc"]:
            put("visual_desc", clean_text(cur["visual_desc"]))
        if cur["comments"] != orig["comments"]:
            put("comments", clean_text(cur["comments"]))
    return workbook_bytes(wb)
