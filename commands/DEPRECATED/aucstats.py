from dependants.reply import reply
from dependants.request import send_request
import re
from html import unescape

COMMAND = "at aucstats"
INFO = "Get the stats of AuroraChat"

def _clean_html(text):
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    text = unescape(text)
    lines = [f"- {line.strip()}" for line in text.splitlines() if line.strip() and not line.strip().startswith("Stats")]
    if not text == "Stats":
        return "\n".join(lines)
    else:
        return


def run(ctx):
    url = "http://104.236.25.60:3072/stats"

    response = send_request(
        payload=None,
        get=True,
        OTHER_URL=url
    )

    if not response:
        print(ctx, "Failed to reach stats server.")
        return

    # Try JSON first
    try:
        data = response.json()
        formatted = "\n".join(f"{k}: {v}" for k, v in data.items())
        reply(f"**AuroraChat Stats**\n{formatted}")

    except Exception:
        cleaned = _clean_html(response.text)
        reply(f"**AuroraChat Stats**\n{cleaned}")
