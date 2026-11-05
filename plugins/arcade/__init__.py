from .handlers.userchecker import check_user
from .handlers.gameloader import game
from .handlers.setup import setup
from .handlers.webserver import the50thserverimadeandineedtokeeprenamingstuffsoeachfunctionhasadifferentnamecolensobcolen, connections
from dependants.reply import reply
import requests
import json
import asyncio

def _gameloaderstart(user, data):
    response = requests.get(f"http://localhost:28944/check/{user}")
    if response.ok:
        result = response.json()
    else:
        raise connections("THERE IS NO CONNECTION")
    if result["status"]:
        pass
    else:
        reponse = requests.post(f"http://localhost:28944/create/{user}")
        if not reponse:
            raise connections(f"ERR - {reponse}")
    asyncio.create_task(game(user, data[0], data))

def start():
    """Start the webserver and setup the DB"""
    setup()
    arcadewebserver = the50thserverimadeandineedtokeeprenamingstuffsoeachfunctionhasadifferentnamecolensobcolen()
    return arcadewebserver  # Return threads for joining later

def handle_message(content, ctx):
    gayme = content.lower().strip()
    asyncio.create_task(reply(gayme))
    print(gayme)
    if gayme.startswith("!arcade "):
        gayme = gayme[8:]
        asyncio.create_task(reply(gayme))
        if not gayme:
            gayme = "games"        
        data = gayme.split(" ")        
    else:
        return
    user = check_user(ctx.get("username")) # Or replace it with something else if it's not a server Aurith runs on...
    if user:
        if user["banned"]:
            asyncio.create_task(reply("You are banned from Aurith"))
        else:
            _gameloaderstart(user, data)
    else:
        asyncio.create_task(reply("You need an account with Aurith first, please run /register to do so!"))

def on_shutdown():
    print("Balls")