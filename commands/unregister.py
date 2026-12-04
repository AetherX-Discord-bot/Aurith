from dependants.reply import reply
import sqlite3
import asyncio

COMMAND = "unregister"
INFO = "Register an account with Aurith."

async def run(ctx):
    username = ctx.get("username")
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if "stink" not in ["Discord", "Fluxer"]:
        exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
        if not exists:
            await reply("You are not on our database!")
        else:
            cursor.execute("DELETE FROM users WHERE AUusername = (?)", (username,))
            conn.commit()
            await reply("Deletion successful?")
    else:
        print(f"Unregister command is not available for platform {ctx.platform}. Please contact expiemaid.")
    conn.close()