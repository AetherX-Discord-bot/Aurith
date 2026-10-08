from dependants.reply import reply
import asyncio

# This is your command information
COMMAND = "at hello"
HIDDEN = True
INFO = None
ARGS = True
DISPLAY = "at hello [anything goes here :3]"
# COMMANDS = ['at hello', 'at hi']

async def run(ctx, full):
    await reply("Hello, I'm Dr. Sex")
    await reply(f"I recieved `{ctx}` (ctx) and `{full}` (full) from bot.py")