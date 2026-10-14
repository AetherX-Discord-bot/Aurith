from dependants.reply import reply
import sqlite3
import asyncio

COMMAND = "register"
INFO = "Register an account with Aurith."

async def run(ctx):
    username = ctx.get("username")
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    if "stink" not in ["Discord", "Fluxer"]:
        exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
        if exists and exists[14] == 1:
            await reply("You are already registered!")
        elif exists and exists[14] == 0:
            cursor.execute("UPDATE users SET resgistered=1 WHERE AUusername=?", (username,))
            conn.commit()
            await reply(f"Registration successful!")
        else:
            cursor.execute("INSERT INTO users (AUusername) VALUES (?)", (username,))
            conn.commit()
            await reply("Registration successful!")
    else:
        print(f"Register command is not available for platform {ctx.platform}. Please contact expiemaid.")
    conn.close()