from .functions import function
from dependants.reply import reply
import asyncio

async def game(user, data):
    await reply(f"Game: {data[0]}\nuser: {user}\ndata: {data}")