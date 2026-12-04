import asyncio
import requests
import json
from dependants.reply import reply

async def grab(user):
    try:
        username = user["au_username"]
        req = requests.get(f"http://localhost:28944/get/{username}").json()
        tokens = req["tokens"]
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
        tokens = None
    if not username:
        await reply("You dont have a username..?\nThere is clearly something wrong")
        return None
    
    return uid, username, display, tokens