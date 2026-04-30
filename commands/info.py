from dependants.reply import reply
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv(dotenv_path=Path(os.getcwd()) / ".env")

COMMAND = "at info"
INFO = "Get information for the bot."

CONFIG = {
    "owner": os.getenv("owner") or None,
    "username": os.getenv("username") or "bot",
    "info": os.getenv("info") or None,
    "website": os.getenv("website") or None
}

def run(ctx):
    try:
        message = f"{CONFIG['username']} information"
        if CONFIG['owner']:
            message += f"{CONFIG['username']} is owned by {CONFIG['owner']}"
        if CONFIG['info']:
            message += CONFIG['info']
        if CONFIG['website']:
            message += CONFIG['website']
        reply(message)
    except Exception as e:
        print(f"An error occurred while running the command: {e}")
        reply("An error occurred while running the command. Please try again later.")