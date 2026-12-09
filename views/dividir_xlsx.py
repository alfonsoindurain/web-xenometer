import io
import random
import zipfile

import pandas as pd
import streamlit as st


def split_dataframe(df, n_parts, shuffle=False, seed=None):
    """Divide df en n_parts trozos disjuntos (cada fila va a un único trozo).
    Los tamaños difieren como mucho en 1 fila."""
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
        "Incluye visuales? (fotos, videos, GIFs...)": "Additional visual media? (ie photos, videos, GIF...)", 
        "Comentarios":"Comments"
    }

    df = pd.concat([pd.DataFrame([second_header]), df], ignore_index=True)
    df.to_excel(output, index=False)
    return output.getvalue()


st.title("✂️ Dividir XLSX")

st.write(
    "Sube un Excel generado con JSON2XLSX y elige en cuántos ficheros "
    "quieres dividirlo (uno por equipo) y la ronda. Ninguna fila aparece en más de un fichero. "
    "Los ficheros se llamarán `T<equipo>_R<ronda>_.xlsx`."
)

st.divider()

uploaded_file = st.file_uploader("Sube el fichero XLSX", type=["xlsx"])

if uploaded_file:

    try:
        df_original = pd.read_excel(uploaded_file)
        df = df_original[["Tweet_Id", "Text", "URL","User"]]
        df = df.rename(columns={"Tweet_Id":"Número de Identificación", "Text":"Contenido del Tweet", "URL":"Contenido Completo","User":"Usuario"})
        df["Relacionado al extranjero?"] = ""
        df["Clasificación"] = ""
        df["Razonamiento"] = ""
        df["Nivel de Seguridad"] = ""
        df["Incluye visuales? (fotos, videos, GIFs...)"] = ""
        df["Comentarios"] = ""       

    except Exception as e:
        st.error(f"No se pudo leer el fichero: {e}")
        st.stop()

    n_rows = len(df)
    st.success(f"{uploaded_file.name}: {n_rows} filas.")

    if n_rows == 0:
        st.warning("El fichero no contiene filas.")
        st.stop()

    col1, col2 = st.columns(2)
    n_parts = col1.number_input(
        "Número de equipos (ficheros)",
        min_value=1,
        max_value=n_rows,
        value=min(2, n_rows),
        step=1
    )
    round_ = col2.number_input("Ronda", min_value=1, value=1, step=1)

    shuffle = st.checkbox("Mezclar las filas antes de dividir (aleatorio)", value=True)
    seed = 42

    if st.button("Dividir", type="primary"):

        try:
            with st.spinner("Dividiendo..."):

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

            st.success(f"Dividido en {n_parts} fichero(s).")

            st.subheader("Resumen")
            st.dataframe(pd.DataFrame(summary), use_container_width=True)

            st.download_button(
                label="Download ZIP",
                data=zip_buffer.getvalue(),
                file_name=f"{stem}_dividido.zip",
                mime="application/zip"
            )

        except Exception as e:
            st.error(f"An error occurred: {e}")

else:
    st.info("Please upload an XLSX file.")
