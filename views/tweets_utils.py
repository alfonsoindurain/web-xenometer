"""Conversión de tweets (formato Zeeschuimer) a tabla. Compartido por varias páginas."""
from datetime import datetime

import pandas as pd

COLUMNS = [
    "Tweet_Id",
    "Date",
    "Date_collected",
    "User",
    "Location",
    "URL",
    "Text",
    "Extended_Entities"
]


def tweets2info(tweets: list):
    info = []

    for tweet in tweets:
        tweet_id = tweet['item_id']

        date1 = tweet['data']['legacy']['created_at']
        date = date1[4:10] + ',' + date1[25:]

        user_result = tweet['data']['core']['user_results']['result']
        name = user_result['core']['screen_name']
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

        # Algunos perfiles no tienen localización: no debe romper la conversión
        location = (user_result.get('location') or {}).get('location', '')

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


def tweets_to_dataframe(tweets: list):
    return pd.DataFrame(tweets2info(tweets), columns=COLUMNS)
