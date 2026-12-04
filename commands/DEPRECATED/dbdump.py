from dependants.reply import reply
import asyncio

# This is your command information
COMMAND = "at dbdump"
HIDDEN = True
INFO = None
ARGS = False
DISPLAY = "at hello [anything goes here :3]"
# COMMANDS = ['at hello', 'at hi']

async def run(ctx):
    if ctx["username"] == "expiemaid": 
        await reply("Working on it")
    else:
        await reply("Not permitted")