import io
import random
import zipfile

import pandas as pd
import streamlit as st
from i18n import tr


def split_dataframe(df, n_parts, shuffle=False, seed=None):
    indices = list(range(len(df)))
    if shuffle:
        random.Random(seed).shuffle(indices)

    base, extra = divmod(len(df), n_parts)
    parts = []
    start = 0
    for i in range(n_parts):
        size = base + (1 if i < extra else 0)
        chunk = indices[start:start + size]
        start += size
        parts.append(df.iloc[chunk])
    return parts


def to_xlsx_bytes(df):
    output = io.BytesIO()
    second_header = {
        "Número de Identificación":"Tweet Number",
        "Contenido del Tweet":"Tweet Content",
        "Contenido Completo":"Full Content (incl. hashtags, etc)",
        "Usuario":"Profile",
        "Relacionado al extranjero?":"Foreigner Related?",
        "Clasificación":"Rating",
        "Razonamiento":"Reason", 
        "Nivel de Seguridad":"Confidence", 
        'Incluye visuales?':'Additional visual media?',
        'Descripción de los visuales':'Additional visual media description',
        "Comentarios":"Comments"
    }

    df = pd.concat([pd.DataFrame([second_header]), df], ignore_index=True)
    df.to_excel(output, index=False)
    return output.getvalue()


st.title(tr("dividir.title"))

st.write(tr("dividir.helper"))

st.divider()

uploaded_file = st.file_uploader(tr("dividir.upload"), type=["xlsx"])

if uploaded_file:

    try:
        df_original = pd.read_excel(uploaded_file)
        df = df_original[["Tweet_Id", "Text", "URL","User"]]
        df = df.rename(columns={"Tweet_Id":"Número de Identificación", "Text":"Contenido del Tweet", "URL":"Contenido Completo","User":"Usuario"})
        df["Relacionado al extranjero?"] = ""
        df["Clasificación"] = ""
        df["Razonamiento"] = ""
        df["Nivel de Seguridad"] = ""
        df["Incluye visuales?"] = ""
        df["Descripción de los visuales"] = ""
        df["Comentarios"] = ""       

    except Exception as e:
        st.error(tr("dividir.upload.error", error=e))
        st.stop()

    n_rows = len(df)
    st.success(tr("dividir.upload.success", name=uploaded_file.name, n_rows=n_rows))

    if n_rows == 0:
        st.warning(tr("dividir.n_rows"))
        st.stop()

    col1, col2 = st.columns(2)
    n_parts = col1.number_input(
        tr("dividir.n_teams"),
        min_value=1,
        max_value=n_rows,
        value=min(2, n_rows),
        step=1
    )
    round_ = col2.number_input(tr("dividir.round"), min_value=1, value=1, step=1)

    shuffle = st.checkbox(tr("dividir.shuffle"), value=True)
    seed = 42

    if st.button(tr("dividir.split"), type="primary"):

        try:
            with st.spinner(tr("dividir.splitting")):

                n_parts = int(n_parts)
                round_ = int(round_)
                parts = split_dataframe(df, n_parts, shuffle, seed)

                stem = uploaded_file.name.rsplit(".", 1)[0]
                zip_buffer = io.BytesIO()
                summary = []

                with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                    for i, part in enumerate(parts, start=1):
                        name = f"T{i}_R{round_}_.xlsx"
                        zf.writestr(name, to_xlsx_bytes(part))
                        summary.append({"Fichero": name, "Filas": len(part)})

            # Comprobación: el reparto no pierde ni repite filas
            assert sum(len(p) for p in parts) == n_rows

            st.success(tr("dividir.n_split", n_parts=n_parts))

            st.subheader(tr("dividir.resume"))
            st.dataframe(pd.DataFrame(summary), use_container_width=True)

            st.download_button(
                label=tr("dividir.dowload.zip"),
                data=zip_buffer.getvalue(),
                file_name=f"{stem}_dividido.zip",
                mime="application/zip"
            )

        except Exception as e:
            st.error(tr("dividir.divide.error", error=e))

else:
    st.info(tr("dividir.empty.upload"))
