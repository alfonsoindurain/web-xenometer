"""Conversión de tweets (formato Zeeschuimer) a tabla. Compartido por varias páginas."""
import json
import shutil
from datetime import datetime
from pathlib import Path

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


def prepare_destination(path):
    """Si el fichero ya existe, lo renombra (…_anterior_<fecha>) en vez de pisarlo."""
    path = Path(path)
    if path.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path.rename(path.with_name(f"{path.stem}_anterior_{stamp}{path.suffix}"))
    return path


def combine_ndjson(files, out_dir, base_name):
    """Une los NDJSON de varias búsquedas en <out_dir>/<base_name>.ndjson, sin duplicar
    tweets (por item_id). Los ficheros por búsqueda se mueven a <out_dir>/por_busqueda/.
    Devuelve (ruta_del_unido, numero_de_tweets)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    seen = set()
    lines = []
    for f in files:
        with open(f, encoding="utf-8-sig") as fh:
            for line in fh:
                if not line.strip():
                    continue
                item_id = json.loads(line).get("item_id")
                if item_id is not None:
                    if item_id in seen:
                        continue
                    seen.add(item_id)
                lines.append(line.rstrip("\n"))

    dest = prepare_destination(out_dir / f"{base_name}.ndjson")
    with open(dest, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")

    # Solo tras escribir bien el unido, se apartan los ficheros por búsqueda
    por_busqueda = out_dir / "por_busqueda"
    por_busqueda.mkdir(exist_ok=True)
    for f in files:
        f = Path(f)
        if f.exists() and f.resolve() != dest.resolve():
            shutil.move(str(f), str(prepare_destination(por_busqueda / f.name)))

    return dest, len(lines)
