import os
import time

import requests

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _ask_gemini(item):
    prompt = (
        "Summarise in 2 sentences using only the text below.\n\n"
        f"Title: {item['title']}\n"
        f"Text: {item['text']}"
    )
    for attempt in range(2):
        response = requests.post(
            API.format(model=os.environ["LLM_MODEL"]),
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=60,
        )
        if response.status_code == 429 and attempt == 0:
            time.sleep(30)  # free tier rate limit: wait, then try once more
            continue
        response.raise_for_status()
        return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def summarize(items):
    """Return one message string. A failed summary still shows the title and link."""
    lines = ["Daily Research Digest"]
    topic = None
    for item in items:
        if item["topic"] != topic:
            topic = item["topic"]
            lines.append(f"\n== {topic[0].upper()}{topic[1:]} ==")
        lines.append(f"\n- {item['title']}")
        if (item.get("text") or "").strip():
            try:
                lines.append(_ask_gemini(item))
            except (requests.RequestException, KeyError, IndexError, ValueError) as error:
                print(f"No summary for {item['url']}: {error!r}")
        lines.append(item["url"])  # the link comes from the item, never the model
    return "\n".join(lines)