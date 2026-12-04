import asyncio
from dependants.reply import reply
from .functions.setup import setup
from .functions import prestart

async def game(user, data):
    try:
        setup()
        return await reply("This is currently...\nBeing worked on :p")
        uid, username, display, tokens = prestart.grab(user)
        if not uid and not username and not display and not tokens or not username and not tokens:
            return await reply("An error occured when getting user information")
    except Exception as e:
        return await reply(e)