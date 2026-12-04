import io

import ndjson
import streamlit as st

from tweets_utils import tweets_to_dataframe


def process_files(uploaded_files):

    tweets = []

    for uploaded_file in uploaded_files:
        content = uploaded_file.getvalue().decode('utf-8-sig')

        file_tweets = ndjson.load(io.StringIO(content))
        tweets.extend(file_tweets)

    return tweets_to_dataframe(tweets)


st.title("🐦 Tweet Data Processor")

st.write(
    "Upload your Zeeschuimer NDJSON files "
    "to convert them into a structured Excel file."
)

st.divider()

uploaded_files = st.file_uploader(
    "Upload NDJSON files",
    type=["ndjson", "json"],
    accept_multiple_files=True
)

if uploaded_files:

    st.success(f"{len(uploaded_files)} file(s) uploaded.")

    if st.button("Generate Excel", type="primary"):

        try:
            with st.spinner("Processing tweets..."):

                df = process_files(uploaded_files)

                output = io.BytesIO()
                df.to_excel(output, index=False)
                output.seek(0)

            st.success(
                f"Successfully processed {len(df)} tweets!"
            )

            st.subheader("Preview")
            st.dataframe(df.head(10), use_container_width=True)

            st.download_button(
                label="Download Excel",
                data=output.getvalue(),
                file_name="tweets_info.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        except Exception as e:
            st.error(f"An error occurred: {e}")

else:
    st.info("Please upload at least one NDJSON file.")
