from dependants.reply import reply
import asyncio

COMMAND = "at credits"
INFO = "Shows the credits for Aurith."

async def run(ctx):
    await reply("https://aurith.net/credits")
    await reply("The original base for Aurith was by Claudiwolf, his own work is AuroraBot.")
    await reply("Eunoia (katieandme) created the icon for Aurith! TYSM!")
    await reply("If you have any questions, suggestions, or want to report a bug, please contact expiemaid.")