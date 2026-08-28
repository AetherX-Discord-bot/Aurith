from dependants.reply import reply
import sqlite3
import time
import hashlib
import asyncio

COMMAND = "at byehex:3"
HIDDEN = True
INFO = "Regenerates the pointless hex for every user in the database."

async def run(ctx):
    try:
        username = ctx.get('username')

        # hard permission gate (because apparently trust is fragile)
        if username != "expiemaid":
            await reply("You are not expiemaid. Access denied. Try again never... because fuck you :3")
            return

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        users = cursor.execute("SELECT AUusername FROM users").fetchall()

        if not users:
            await reply("No users found. Empty database. Sad owo.")
            conn.close()
            return

        updated_count = 0
        base_time = int(time.time())

        for i, (user,) in enumerate(users):
            salt = f"{user}:{base_time}:{i}"
            new_hex = hashlib.sha256(salt.encode('utf-8')).hexdigest()

            cursor.execute(
                "UPDATE users SET pointless_hexadecimal=? WHERE AUusername=?",
                (new_hex, user)
            )
            updated_count += 1

        conn.commit()
        conn.close()

        await reply(f"All {updated_count} hex values have been reset... why not")

    except Exception as e:
        print(f"An error occurred during hex regeneration: {e}")