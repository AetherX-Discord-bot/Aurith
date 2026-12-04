from dependants.reply import reply
import asyncio

INFO = "Get information about Superior Flame (SF)"
ARGS = True
HIDDEN = True
COMMANDS = ['sf', 'at superiorflame', 'at superior flame', 'at sf']

def run(ctx, full):
    try:
        content = full[9:].strip()
        ctx_info = f"Username: {ctx.get('username')}, Platform: {ctx.get('platform')}"
        asyncio.run(reply("Superior Flame (SF) is a discord server run by \"d3xterm0rgan_1 (Dexter Morgan)\", \"Grewn Maid\" is the most known person there..."))
        asyncio.run(reply("Their invite link is https://discord.gg/cDnt9bk4x7"))
    except Exception as e:
        print(f"An error occurred while running the command: {e}")
        asyncio.run(reply("An error occurred while running the command. Please try again later."))