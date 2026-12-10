import io
import re

import pandas as pd
import streamlit as st

import github_storage as gh

ID_COL = 'Número de Indentificación'
TEXT_COL = 'Contenido del Tweet '


def merge_excel_files(files, team, round_, drop_header_row=True):
    # Mismo criterio que el script original: T{team}_R{round}... en el nombre.
    # (?!\d) evita que R1 coja también R12, R13...
    pattern = re.compile(rf'^T{team}_R{round_}(?!\d)')
    selected = [f for f in files if f.name.endswith('.xlsx') and pattern.match(f.name)]

    if not selected:
        raise ValueError(f"Ningún fichero empieza por T{team}_R{round_}.")

    data_frames = []
    names = []

    for file in selected:
        df = pd.read_excel(file)

        # Nombre de la persona: última palabra del fichero, sin extensión
        name = file.name.split(' ')[-1].split('.')[0]
        names.append(name)

        df.rename(columns={
            'Relacionado al extranjero?': f'{name} Relevante',
            'Clasificación ': f'{name} Clasificación',
            'Razonamiento ': f'{name} Razonamiento',
            'Nivel de Seguridad ': f'{name} Confianza',
            'Comentarios': f'{name} Comentarios'
        }, inplace=True)

        df = df[[ID_COL, TEXT_COL,
                 f'{name} Relevante', f'{name} Clasificación', f'{name} Razonamiento',
                 f'{name} Confianza', f'{name} Comentarios']]
        data_frames.append(df)

    merged_df = data_frames[0]
    for df in data_frames[1:]:
        merged_df = pd.merge(merged_df, df, on=[ID_COL, TEXT_COL], how='outer')

    classification_columns = [f"{name} Clasificación" for name in names]
    merged_df["Nota Final"] = merged_df[classification_columns].mode(axis=1)[0]

    relevant_columns = [f"{name} Relevante" for name in names]
    mask = (merged_df[relevant_columns] == "No").all(axis=1)
    merged_df.loc[mask, "Nota Final"] = "No"

    if drop_header_row:
        merged_df = merged_df.drop([0])  # quita el segundo encabezado

    return merged_df, [f.name for f in selected], names


def build_storage_items(uploaded_files, used_files, team, round_, merged_bytes):
    """Qué se guarda en GitHub (rutas relativas a la carpeta indicada en la web):
    originales/T<equipo>/<fichero>.xlsx  y  unidos/T<equipo>/<fichero unido>.xlsx"""
    items = [
        (f"originales/T{team}/{f.name}", f.getvalue())
        for f in uploaded_files if f.name in used_files
    ]
    items.append((f"unidos/T{team}/T{team}_R{round_} merged_output.xlsx", merged_bytes))
    return items


st.title("🧩 Unicer XLSX")

st.write(
    "Sube los Excel de anotación de un equipo y una ronda "
    "(`T{equipo}_R{ronda} ... Nombre.xlsx`) para unirlos en un único fichero."
)

st.divider()

col1, col2 = st.columns(2)
team = col1.number_input("Equipo", min_value=1, value=1, step=1)
round_ = col2.number_input("Ronda", min_value=1, value=1, step=1)

drop_header_row = st.checkbox("Quitar el segundo encabezado (primera fila de datos)", value=True)

uploaded_files = st.file_uploader(
    "Sube los ficheros XLSX",
    type=["xlsx"],
    accept_multiple_files=True
)

gh_settings = gh.settings_ui({}, key_prefix="etiquetados", default_folder="etiquetados")

if uploaded_files:

    st.success(f"{len(uploaded_files)} file(s) uploaded.")

    if st.button("Unir Excel", type="primary"):

        # Comprobar GitHub ANTES de procesar: token válido y repo privado
        try:
            with st.spinner("Comprobando GitHub..."):
                gh.preflight(gh_settings)
        except Exception as e:
            st.error(f"GitHub: {e}")
            st.stop()

        try:
            with st.spinner("Uniendo ficheros..."):

                merged_df, used_files, names = merge_excel_files(
                    uploaded_files, int(team), int(round_), drop_header_row
                )

                output = io.BytesIO()
                merged_df.to_excel(output, index=False)
                output.seek(0)

            st.success(
                f"Unidos {len(used_files)} ficheros ({', '.join(names)}): "
                f"{len(merged_df)} filas."
            )

            ignored = [f.name for f in uploaded_files if f.name not in used_files]
            if ignored:
                st.warning("Ignorados por no coincidir con el equipo/ronda: " + ", ".join(ignored))

            st.subheader("Preview")
            st.dataframe(merged_df.head(10), use_container_width=True)

            st.download_button(
                label="Download Excel",
                data=output.getvalue(),
                file_name=f"T{int(team)}_R{int(round_)} merged_output.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if gh_settings["enabled"]:
                try:
                    with st.spinner("Subiendo a GitHub (repo privado)..."):
                        items = build_storage_items(
                            uploaded_files, used_files, int(team), int(round_), output.getvalue()
                        )
                        pushed = gh.push_files(gh_settings, items, use_date=False)
                    st.success(
                        f"Subidos a GitHub: {len(pushed) - 1} fichero(s) de entrada + el unido."
                    )
                    for remote_path, url in pushed:
                        st.markdown(f"- [{remote_path}]({url})")
                except Exception as e:
                    st.error(f"No se pudo subir a GitHub: {e}")

        except Exception as e:
            st.error(f"An error occurred: {e}")

else:
    st.info("Please upload at least one XLSX file.")
