from dependants.reply import reply
import sqlite3
import asyncio

COMMAND = "at news"
ARGS = True
INFO = "See the news about either AuroraChat or Aurith!"
CREATEPERMITTED = ["expiemaid", "orstando", "virtualleee", "virt"]

def verify(conn):
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS news (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        meesage TEXT
                    )''')
    conn.commit()

async def run(ctx, full):
    try:
        conn = sqlite3.connect('database.db')
        verify(conn)
        cursor = conn.cursor()

        if full.startswith("at news create "):
            cnews = full[15:].strip()
            if ctx.get('username').lower().strip() not in CREATEPERMITTED:
                await reply("You do not have sufficient perms")
                return
            cursor.execute("INSERT INTO news (meesage) VALUES (?)", (cnews,))
            conn.commit()
            await reply("done :3")
        elif full.startswith("at news delete "):
            news_id = full[15:].strip()
            if ctx.get('username').lower().strip() not in CREATEPERMITTED:
                await reply("You do not have sufficient perms")
                return
            cursor.execute("DELETE FROM news WHERE id=?", (news_id,))
            conn.commit()
            await reply("done :3")
        else:

            news_id = full[8:].strip()

            if news_id:
                # Get specific news by ID
                cursor.execute("SELECT id, meesage FROM news WHERE id=?", (news_id,))
                row = cursor.fetchone()

                if row:
                    await reply(f"[News #{row[0]}] {row[1]}")
                else:
                    await reply("That news entry doesn't exist.")
            else:
                # Get latest news (highest ID)
                cursor.execute("SELECT id, meesage FROM news ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()

                if row:
                    await reply(f"[Latest News #{row[0]}] {row[1]}")
                else:
                    await reply("No news has been posted yet.")

        conn.close()

    except Exception as e:
        print(f"An error occurred while running the command: {e}")
        await reply("An error occurred while running the command. Please try again later.")