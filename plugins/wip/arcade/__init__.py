from .handlers.userchecker import check_user
from .handlers.gameloader import game
from dependants.reply import reply
import asyncio

def handle_message(content, ctx):
    game = content.lower().strip()
    print(game)
    if game.startswith("!arcade "):
        game = game[8:]
    else:
        return
    user = check_user(ctx.get("username"))
    if user:
        if user.get("banned"):
            asyncio.create_task(reply("You are banned from Aurith"))
        else:
            asyncio.create_task(game(user, game))

def on_shutdown():
    print("Balls")