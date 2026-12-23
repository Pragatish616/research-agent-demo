import os

import requests

LIMIT = 4000  # Telegram allows 4096; leave some room


def _split(text):
    """Cut long text into pieces, at a line break where possible."""
    while len(text) > LIMIT:
        cut = text.rfind("\n", 0, LIMIT)
        if cut <= 0:
            cut = LIMIT
        yield text[:cut]
        text = text[cut:].lstrip("\n")
    if text:
        yield text


def send(text):
    """Send text to Telegram. Raises an error if it fails."""
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    for part in _split(text):
        response = requests.post(
            url,
            data={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": part},
            timeout=30,
        )
        response.raise_for_status()