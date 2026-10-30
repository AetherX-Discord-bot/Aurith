import asyncio
import requests
from dependants.reply import reply

async def grab(user):
    try:
        username = user["au_username"]
        try:
            display = user["display"]
            uid = user["id"]
        except:
            uid = None
            display = None
    except:
        username = None
        uid = None
        display = None
    if not username:
        await reply("You dont have a username..?\nThere is clearly something wrong")
        return None
    
    return uid, username, display, tokens