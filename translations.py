"""Textos de la interfaz en cada idioma. Es el único fichero que hay que editar para traducir.

- Las claves llevan como prefijo la pestaña (anotar., consenso.) o common. si se comparten.
- Los {marcadores} se rellenan desde el código: tr("clave", n=3).
- Cada idioma debe tener las mismas claves. Compruébalo con:  python translations.py
"""

DEFAULT_LANG = "es"
LANGUAGES = {"es": "Español", "en": "English"}     # para añadir un idioma: aquí y en TEXTS

TEXTS = {
    "es": {

        # Menú (títulos de las pestañas)
        "nav.dividir": "Dividir XLSX",
        "nav.anotar": "Anotar tweets",
        "nav.consenso": "Consenso",
        "nav.scraping_x": "Scraping X",
        "nav.uploader": "Almacenar en repositorio",

        # Comunes
        "common.yes": "Sí",
        "common.no": "No",
        "common.high": "Alto",
        "common.medium": "Medio",
        "common.low": "Bajo",
        "common.prev": "← Anterior",

        # Pestaña Dividir
        "dividir.title": "✂️ Dividir XLSX",
        "dividir.helper": "Sube un Excel generado con JSON2XLSX y elige en cuántos ficheros quieres dividirlo (uno por equipo) y la ronda. Ninguna fila aparece en más de un fichero. Los ficheros se llamarán `T<equipo>_R<ronda>_.xlsx`.",
        "dividir.upload": "Sube el fichero XLSX",
        "dividir.upload.error": "No se pudo leer el fichero: {error}",
        "dividir.upload.success": "{name}: {n_rows} filas.",
        "dividir.n_rows": "El fichero no contiene filas.",
        "dividir.n_teams": "Número de equipos (ficheros)",
        "dividir.round": "Ronda",
        "dividir.shuffle": "Mezclar las filas antes de dividir (aleatorio)",
        "dividir.split": "Dividir",
        "dividir.splitting": "Dividiendo...",
        "dividir.n_split": "Dividido en {n_parts} fichero(s).",
        "dividir.resume": "Resumen",
        "dividir.dowload.zip": "Download ZIP",
        "dividir.divide.error": "Ha ocurrido un error durante la división: {error}",
        "dividir.empty.upload": "Por favor, sube un archivo XLSX.",

        # Pestaña Anotar
        "anotar.title": "📝 Anotar tweets",
        "anotar.upload.intro": "Sube el Excel con los tweets. De él se leen el número, el contenido, el enlace y el usuario de cada uno. Todo se procesa en tu navegador.",
        "anotar.upload.label": "Archivo .xlsx",
        "anotar.upload.help": "Acepta el Excel de datos original, un fichero ya dividido (T1_R12_….xlsx) o un Excel de anotación empezado.",
        "anotar.upload.prompt": "Sube un archivo para empezar.",
        "anotar.upload.error": "No se pudo leer el archivo: {error}",
        "anotar.upload.empty": "El archivo no contiene tweets.",
        "anotar.upload.kind_template": "Excel de anotación",
        "anotar.upload.kind_scraping": "Excel original (se convierte al formato de anotación)",
        "anotar.upload.read": "**{name}** · {n} tweets leídos · {done} ya anotados",
        "anotar.upload.columns": "{kind}. Columnas detectadas: ✓ Número · ✓ Contenido · ✓ Enlace · ✓ Usuario",
        "anotar.upload.keep": "Conservar lo ya anotado y continuar donde lo dejaste",
        "anotar.upload.start": "Empezar a anotar →",
        "anotar.error.format": "No reconozco el formato. Se esperaba el Excel de anotación (columnas «Número de Indentificación», «Contenido del Tweet», «Contenido Completo», «Usuario», «Relacionado al extranjero?»...) o el del scraping (columnas Text, URL, User). Faltan: {missing}.",
        "anotar.sidebar.progress": "{done} / {total} anotados",
        "anotar.filter.label": "Mostrar",
        "anotar.filter.all": "Todos",
        "anotar.filter.pending": "Pendientes",
        "anotar.filter.done": "Hechos",
        "anotar.person": "Nombre del etiquetador (para el nombre del fichero)",
        "anotar.download": "Descargar Excel",
        "anotar.download_hint": "Descarga el Excel de vez en cuando: si recargas la página, se pierde el progreso.",
        "anotar.load_other": "Cargar otro archivo",
        "anotar.view_on_x": "Ver en X",
        "anotar.foreign": "¿Relacionado al extranjero?",
        "anotar.conf": "Nivel de seguridad",
        "anotar.rating": "Clasificación",
        "anotar.rating_hint_none": "Elige una clasificación para ver cuántas descripciones tiene.",
        "anotar.rating_hint": "**{rating}** · {n} descripciones posibles",
        "anotar.guide_button": "Ver guía completa",
        "anotar.guide.title": "Guía de clasificación",
        "anotar.guide.caption": "Cada valor tiene varias descripciones posibles.",
        "anotar.guide.group": "**{rating}** · {n} descripciones{selected}",
        "anotar.guide.selected": " · seleccionado",
        "anotar.reason": "Razonamiento",
        "anotar.comments": "Comentarios",
        "anotar.visual": "¿Incluye visuales? (fotos, vídeos, GIFs…)",
        "anotar.visual_desc": "Descripción de los visuales",
        "anotar.visual_placeholder": "Describe la foto, el vídeo o el GIF",
        "anotar.next": "Guardar y siguiente →",
        "anotar.pending": "Pendiente",
        "anotar.locked":"No relevante: el resto de campos está oculto (se conservan si cambias a Sí)",

        # Pestaña Consenso
        "consenso.title": "🧮 Consenso de anotaciones",
        "consenso.upload.intro": "Sube los ficheros rellenados por los anotadores. Deben compartir la misma raíz (por ejemplo `T1_R12_Pedro.xlsx`, `T1_R12_Marcos.xlsx`); el nombre de cada anotador se toma del nombre del fichero. Todo se procesa en tu navegador.",
        "consenso.upload.label": "Ficheros .xlsx de los anotadores",
        "consenso.upload.prompt": "Sube al menos dos ficheros para empezar.",
        "consenso.upload.min": "Hacen falta al menos dos ficheros para comparar.",
        "consenso.col.file": "Fichero",
        "consenso.col.annotator": "Anotador",
        "consenso.col.tweets": "Tweets",
        "consenso.col.annotated": "Anotados",
        "consenso.upload.summary": "**Raíz común: {root}** · {annotators} anotadores · {total} tweets  \n{agree} con acuerdo total · {pending} con diferencias por resolver",
        "consenso.warn.roots": "Los ficheros no comparten la misma raíz: {roots}.",
        "consenso.warn.noroot": "No se detecta una raíz común en los nombres de los ficheros.",
        "consenso.warn.partial": "{n} tweets no aparecen en todos los ficheros; se comparan solo los anotadores que los tienen.",
        "consenso.error.format": "{file}: no tiene el formato de anotación (cabeceras de la plantilla).",
        "consenso.upload.start": "Empezar a revisar →",
        "consenso.files": "ficheros",
        "consenso.sidebar.title": "**Consenso · {root}**",
        "consenso.sidebar.stats": "{agree} acuerdo total · {pending} por resolver · {resolved} resueltos",
        "consenso.filter.label": "Mostrar",
        "consenso.filter.all": "Todos",
        "consenso.filter.pending": "Por resolver",
        "consenso.filter.resolved": "Resueltos",
        "consenso.tag.agree": "acuerdo total",
        "consenso.tag.resolved": "resuelto",
        "consenso.tag.pending": "{n} dif.",
        "consenso.download": "Descargar Excel",
        "consenso.download_hint": "Descarga el Excel de vez en cuando: si recargas la página, se pierde el progreso.",
        "consenso.load_other": "Cargar otros ficheros",
        "consenso.annotators": "Anotadores: ",
        "consenso.root_label": "· raíz {root}",
        "consenso.state.agree": "Acuerdo total: todos los campos se han rellenado automáticamente.",
        "consenso.state.pending": "{n} campos con diferencias por resolver.",
        "consenso.state.resolved": "Resuelto.",
        "consenso.col.field": "Campo",
        "consenso.col.final": "Resultado final",
        "consenso.field.foreign": "¿Relacionado al extranjero?",
        "consenso.field.rating": "Clasificación",
        "consenso.field.conf": "Nivel de seguridad",
        "consenso.field.visual": "¿Incluye visuales?",
        "consenso.field.visual_desc": "Descripción visuales",
        "consenso.field.reason": "Razonamiento",
        "consenso.field.comments": "Comentarios",
        "consenso.chip.agree": "Acuerdo {k}/{n}",
        "consenso.chip.diff": "Diferente",
        "consenso.use_value": "Usar {value} ({n} de {m})",
        "consenso.use_value_quoted": "Usar «{value}» ({n} de {m})",
        "consenso.choose": "Elegir…",
        "consenso.visual_desc": "Descripción de los visuales",
        "consenso.visual_placeholder": "Describe la foto, el vídeo o el GIF",
        "consenso.text_placeholder": "Escribe o elige uno",
        "consenso.use_text": "Usar el texto de {name}",
        "consenso.final_label": "{field} final",
        "consenso.resolve_next": "Resolver y siguiente →",
        "consenso.locked": "Bloqueado por no estar relacionado con el extranjero",
        "consenso.edit":"Editar",
        "consenso.edit_help": "Cambiar este valor aunque haya acuerdo",
        "consenso.col.edit": "Editar",
        "consenso.chip.edit": "Editando",

        # Guía de clasificación: varias descripciones por valor
        "guide.-3":
            "Hace un llamado a la adopción de medidas/políticas violentas o perjudiciales. \n Usa lenguaje despectivo y xenofóbico. \n Llamados a la acción que claramente perjudican a los inmigrantes. \n Hashtag xenofóbico que hace un llamado a una acción o usa un verbo (Ex. #deportallimmigrants/#arrestalosinmigrantes)"
        ,
        "guide.-2": 
            "Abiertamente odioso hacia un grupo extranjero- Ciberodio hacia un grupo extranjero. \n Apoya abiertamente a organizaciones/políticas/movimientos xenófobos. \n Pone a grupos extranjeros o entidades proinmigrantes en una luz negativa dando ejemplos concretos. \n Apoya la acción que claramente desfavorece a los inmigrantes. \n Critica la política que claramente favorece a los inmigrantes. \n Hashtags xenófobos que no llaman a la acción o usan un verbo (Ex. #Immigrantssuck/#inmigrantesingratos)."
        ,
        "guide.-1": 
            "Incitar indirectamente al odio hacia un grupo extranjero utilizando un lenguaje codificado o sugestivo. \n Comentarios antihumanitarios/en contra de la ayuda humanitaria. \n Comentarios racistas que no se dirigen específicamente a los extranjeros"
        ,
        "guide.0": 
            "Comparte hechos, estadísticas o noticias sobre grupos extranjeros y organizaciones/políticas relacionadas con el extranjero, pero no hace comentarios"
        ,
        "guide.1": 
            "Expresa una oposición abstracta contra la xenofobia. \n Comentarios a favor de la ayuda humanitaria. \n Comentarios antirracistas que no se refieren específicamente a los extranjeros."
        ,
        "guide.2": 
            "Critica/condena actos xenófobos específicos o políticas que claramente desfavorecen a extranjeros. \n Apoya abiertamente a los movimientos/políticas/organizaciones que son pro extranjeros. \n Coloca a grupos extranjeros o entidades pro inmigrantes en una luz positiva dando ejemplo concreto. \n Encomienda la acción o la política que beneficia claramente a los extranjeros. \n Hashtags pro extranjero que no piden acción o usa un verbo (Ex. #ICEsucks)."
        ,
        "guide.3": 
            "Llama a la movilización en contra de actos xenófobos hace un llamado a actos que benefician a los extranjeros. \n Comparte la historia de una víctima de xenofobia. \n Hashtags a favor de extranjeros que llaman a la acción o usan un verbo (Ej. #abolishICE)."
        ,
    },
    "en": {

        # Menú (títulos de las pestañas)
        "nav.dividir": "Split XLSX",
        "nav.anotar": "Annotate tweets",
        "nav.consenso": "Consensus",
        "nav.scraping_x": "X scraping",
        "nav.uploader": "Upload to repository",

        # Comunes
        "common.yes": "Yes",
        "common.no": "No",
        "common.high": "High",
        "common.medium": "Medium",
        "common.low": "Low",
        "common.prev": "← Previous",

        # Pestaña Dividir
        "dividir.title": "✂️ Split XLSX",
        "dividir.helper": "Upload an Excel file generated by the scraper, select how many resulting files you want (one per labelling team) and indicate the labelling round. No Tweet will be share accross files. The resulting files will be named `T<team>_R<round>_.xlsx`",
        "dividir.upload": "Upload the XLSX file",
        "dividir.upload.error": "The file could not be read: {error}",
        "dividir.upload.success": "{name}: {n_rows} rows.",
        "dividir.n_rows": "The uploaded file has now suitable rows.",
        "dividir.n_teams": "Number of teams (files)",
        "dividir.round": "Round",
        "dividir.shuffle": "Shuffle the rows before splitting (random)",
        "dividir.split": "Split",
        "dividir.splitting": "Splitting...",
        "dividir.n_split": "File split in {n_parts} file(s).",
        "dividir.resume": "Resume",
        "dividir.dowload.zip": "Download ZIP",
        "dividir.divide.error": "An error has occured during the splitting process: {error}",
        "dividir.empty.upload": "Upload an XLSX file.",

        # Pestaña Anotar
        "anotar.title": "📝 Annotate tweets",
        "anotar.upload.intro": "Upload the Excel file with the tweets. The number, content, link and user of each tweet are read from it. Everything is processed in your browser.",
        "anotar.upload.label": "Excel file (.xlsx)",
        "anotar.upload.help": "Accepts the scraping Excel (resultado_scraping_ronda_X.xlsx), an already split file (T1_R12_….xlsx) or an annotation Excel in progress.",
        "anotar.upload.prompt": "Upload a file to get started.",
        "anotar.upload.error": "The file could not be read: {error}",
        "anotar.upload.empty": "The file contains no tweets.",
        "anotar.upload.kind_template": "Annotation Excel",
        "anotar.upload.kind_scraping": "Scraping Excel (converted to the annotation format)",
        "anotar.upload.read": "**{name}** · {n} tweets read · {done} already annotated",
        "anotar.upload.columns": "{kind}. Detected columns: ✓ Number · ✓ Content · ✓ Link · ✓ User",
        "anotar.upload.keep": "Keep existing annotations and continue where you left off",
        "anotar.upload.start": "Start annotating →",
        "anotar.error.format": "Unrecognized format. Expected the annotation Excel (columns «Número de Indentificación», «Contenido del Tweet», «Contenido Completo», «Usuario», «Relacionado al extranjero?»...) or the scraping one (columns Text, URL, User). Missing: {missing}.",
        "anotar.sidebar.progress": "{done} / {total} annotated",
        "anotar.filter.label": "Show",
        "anotar.filter.all": "All",
        "anotar.filter.pending": "Pending",
        "anotar.filter.done": "Done",
        "anotar.person": "Name of labeller (for the file name)",
        "anotar.download": "Download Excel",
        "anotar.download_hint": "Download the Excel from time to time: if you reload the page, your progress is lost.",
        "anotar.load_other": "Load another file",
        "anotar.view_on_x": "View on X",
        "anotar.foreign": "Foreigner related?",
        "anotar.conf": "Confidence level",
        "anotar.rating": "Rating",
        "anotar.rating_hint_none": "Pick a rating to see how many descriptions it has.",
        "anotar.rating_hint": "**{rating}** · {n} possible descriptions",
        "anotar.guide_button": "View full guide",
        "anotar.guide.title": "Rating guide",
        "anotar.guide.caption": "Each value has several possible descriptions.",
        "anotar.guide.group": "**{rating}** · {n} descriptions{selected}",
        "anotar.guide.selected": " · selected",
        "anotar.reason": "Reasoning",
        "anotar.comments": "Comments",
        "anotar.visual": "Includes visuals? (photos, videos, GIFs…)",
        "anotar.visual_desc": "Description of the visuals",
        "anotar.visual_placeholder": "Describe the photo, video or GIF",
        "anotar.next": "Save and next →",
        "anotar.pending": "Pending",
        "anotar.locked":"Not relevant: the remaining fields are hidden (they are kept if you switch back to Yes)",

        # Pestaña Consenso
        "consenso.title": "🧮 Annotation consensus",
        "consenso.upload.intro": "Upload the files filled in by the annotators. They must share the same root (for example `T1_R12_Pedro.xlsx`, `T1_R12_Marcos.xlsx`); each annotator's name is taken from the file name. Everything is processed in your browser.",
        "consenso.upload.label": "Annotators' .xlsx files",
        "consenso.upload.prompt": "Upload at least two files to get started.",
        "consenso.upload.min": "At least two files are needed to compare.",
        "consenso.col.file": "File",
        "consenso.col.annotator": "Annotator",
        "consenso.col.tweets": "Tweets",
        "consenso.col.annotated": "Annotated",
        "consenso.upload.summary": "**Common root: {root}** · {annotators} annotators · {total} tweets  \n{agree} with full agreement · {pending} with differences to resolve",
        "consenso.warn.roots": "The files do not share the same root: {roots}.",
        "consenso.warn.noroot": "No common root detected in the file names.",
        "consenso.warn.partial": "{n} tweets do not appear in all files; only the annotators who have them are compared.",
        "consenso.error.format": "{file}: does not have the annotation format (template headers).",
        "consenso.upload.start": "Start reviewing →",
        "consenso.files": "files",
        "consenso.sidebar.title": "**Consensus · {root}**",
        "consenso.sidebar.stats": "{agree} full agreement · {pending} to resolve · {resolved} resolved",
        "consenso.filter.label": "Show",
        "consenso.filter.all": "All",
        "consenso.filter.pending": "To resolve",
        "consenso.filter.resolved": "Resolved",
        "consenso.tag.agree": "full agreement",
        "consenso.tag.resolved": "resolved",
        "consenso.tag.pending": "{n} diff.",
        "consenso.download": "Download Excel",
        "consenso.download_hint": "Download the Excel from time to time: if you reload the page, your progress is lost.",
        "consenso.load_other": "Load other files",
        "consenso.annotators": "Annotators: ",
        "consenso.root_label": "· root {root}",
        "consenso.state.agree": "Full agreement: all fields were filled in automatically.",
        "consenso.state.pending": "{n} fields with differences to resolve.",
        "consenso.state.resolved": "Resolved.",
        "consenso.col.field": "Field",
        "consenso.col.final": "Final result",
        "consenso.field.foreign": "Foreigner related?",
        "consenso.field.rating": "Rating",
        "consenso.field.conf": "Confidence level",
        "consenso.field.visual": "Includes visuals?",
        "consenso.field.visual_desc": "Visuals description",
        "consenso.field.reason": "Reasoning",
        "consenso.field.comments": "Comments",
        "consenso.chip.agree": "Agreement {k}/{n}",
        "consenso.chip.diff": "Different",
        "consenso.use_value": "Use {value} ({n} of {m})",
        "consenso.use_value_quoted": "Use “{value}” ({n} of {m})",
        "consenso.choose": "Choose…",
        "consenso.visual_desc": "Description of the visuals",
        "consenso.visual_placeholder": "Describe the photo, video or GIF",
        "consenso.text_placeholder": "Write or pick one",
        "consenso.use_text": "Use {name}'s text",
        "consenso.final_label": "Final {field}",
        "consenso.resolve_next": "Resolve and next →",
        "consenso.locked": "Locked due to not being foreign related",
        "consenso.edit":"Edit",
        "consenso.edit_help": "Change this value even though annotators agree",
        "consenso.col.edit": "Edit",
        "consenso.chip.edit": "Editing",

        # Guía de clasificación: varias descripciones por valor
        "guide.-3": 
            "Calls for the adoption of violent or harmful measures/policies. \n Uses derogatory and xenophobic language. \n Calls to action that clearly harm immigrants. \n Xenophobic hashtag that calls for an action or uses a verb (e.g. #deportallimmigrants/#arrestalosinmigrantes)."
        ,
        "guide.-2": 
            "Openly hateful toward a foreign group – cyberhate toward a foreign group. \n Openly supports xenophobic organizations/policies/movements. \n Portrays foreign groups or pro-immigrant entities in a negative light, giving concrete examples. \n Supports action that clearly disadvantages immigrants. \n Criticizes policy that clearly favors immigrants. \n Xenophobic hashtags that do not call for action or use a verb (e.g. #Immigrantssuck/#inmigrantesingratos)."
        ,
        "guide.-1": 
            "Indirectly incites hatred toward a foreign group using coded or suggestive language. \n Anti-humanitarian comments/comments against humanitarian aid. \n Racist comments not specifically directed at foreigners."
        ,
        "guide.0": 
            "Shares facts, statistics or news about foreign groups and foreigner-related organizations/policies, without commenting."
        ,
        "guide.1": 
            "Expresses abstract opposition to xenophobia. \n Comments in favor of humanitarian aid. \n Anti-racist comments not specifically referring to foreigners."
        ,
        "guide.2": 
            "Criticizes/condemns specific xenophobic acts or policies that clearly disadvantage foreigners. \n Openly supports pro-foreigner movements/policies/organizations. \n Portrays foreign groups or pro-immigrant entities in a positive light, giving a concrete example. \n Endorses action or policy that clearly benefits foreigners. \n Pro-foreigner hashtags that do not ask for action or use a verb (e.g. #ICEsucks)."
        ,
        "guide.3": 
            "Calls for mobilization against xenophobic acts/calls for acts that benefit foreigners. \n Shares the story of a victim of xenophobia. \n Hashtags in favor of foreigners that call for action or use a verb (e.g. #abolishICE)."
        ,
    },
}


if __name__ == "__main__":
    base = set(TEXTS[DEFAULT_LANG])
    for lang, texts in TEXTS.items():
        missing = sorted(base - set(texts))
        extra = sorted(set(texts) - base)
        print(f"{lang}: faltan {len(missing)} {missing} | sobran {len(extra)} {extra}")
