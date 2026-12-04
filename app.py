
from datetime import datetime
import pandas as pd
import ndjson
import streamlit as st
import io


def tweets2info(tweets: list):
    info = []

    for tweet in tweets:
        tweet_id = tweet['item_id']

        date1 = tweet['data']['legacy']['created_at']
        date = date1[4:10] + ',' + date1[25:]

        name = tweet['data']['core']['user_results']['result']['core']['screen_name']
        msg = tweet['data']['legacy']['full_text']

        url = 'https://x.com/' + name + '/status/' + str(tweet_id)

        extended_entities_root = tweet['data']['legacy'].get('extended_entities')
        extended_entities = []

        if extended_entities_root is not None:
            for media in extended_entities_root['media']:
                extended_entities.append(media['type'])

        timestamp = tweet['timestamp_collected'] / 1000
        date_collected = datetime.fromtimestamp(timestamp)
        date_collected = date_collected.strftime("%b %d, %Y")

        location = tweet['data']['core']['user_results']['result']['location']['location']

        info.append([
            tweet_id,
            date,
            date_collected,
            name,
            location,
            url,
            msg,
            extended_entities
        ])

    return info


def process_files(uploaded_files):

    tweets = []

    for uploaded_file in uploaded_files:
        content = uploaded_file.getvalue().decode('utf-8-sig')

        file_tweets = ndjson.load(io.StringIO(content))
        tweets.extend(file_tweets)

    info = tweets2info(tweets)

    columns = [
        "Tweet_Id",
        "Date",
        "Date_collected",
        "User",
        "Location",
        "URL",
        "Text",
        "Extended_Entities"
    ]

    df = pd.DataFrame(info, columns=columns)

    return df


st.set_page_config(
    page_title="Tweet Data Processor",
    page_icon="🐦",
    layout="centered"
)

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
