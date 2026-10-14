from dependants.reply import reply
import sqlite3
import asyncio

COMMAND = "register"
INFO = "Register an account with Aurith."

async def run(ctx):
    username = ctx.get("username")
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if "stink" not in ["Discord", "Fluxer"]:
        exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
        if exists and exists['registered'] == 1:
            await reply("You are already registered!")
        elif exists and exists["registered"] == 0:
            cursor.execute("UPDATE users SET registered=1 WHERE AUusername=?", (username,))
            conn.commit()
            await reply(f"Registration successful!")
        else:
            cursor.execute("INSERT INTO users (AUusername, registered) VALUES (?, ?)", (username, 1,))
            conn.commit()
            await reply("Registration successful!")
    else:
        print(f"Register command is not available for platform {ctx.platform}. Please contact expiemaid.")
    conn.close()