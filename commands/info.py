from dependants.reply import reply
from dotenv import load_dotenv
from pathlib import Path
import os
import asyncio

load_dotenv(dotenv_path=Path(os.getcwd()) / ".env")

COMMAND = "at info"
INFO = "Get information for the bot."

CONFIG = {
    "owner": os.getenv("owner") or None,
    "username": os.getenv("username") or "bot",
    "info": os.getenv("info") or None,
    "website": os.getenv("website") or None,
    "credits": os.getenv("credits") or None
}

async def run(ctx):
    try:
        message = f"Bot: {CONFIG['username']}'s information"
        if CONFIG['owner']:
            message += f"\n{CONFIG['username']} is owned by {CONFIG['owner']}"
        if CONFIG['info']:
            message += f"\n{CONFIG['info']}"
        if CONFIG['website']:
            message += f"\n{CONFIG['website']}"
        if CONFIG['credits']:
            message += f"\nCredits: {CONFIG['credits']}"
        if not any([CONFIG['owner'], CONFIG['info'], CONFIG['website'], CONFIG['credits']]):
            message += "\nThere IS no information available for this bot... what losers made this bot?"
        await reply(message))
    except Exception as e:
        print(f"An error occurred while running the command: {e}")
        await reply("An error occurred while running the command. Please try again later.")