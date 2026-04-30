from dependants.reply import reply
import sqlite3

COMMAND = "at news"
ARGS = True
INFO = "See the news about either AuroraChat or Aurith!"
CREATEPERMITTED = ["lmutt090", "orstando", "virtualleee", "virt"]

def verify(conn):
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS news (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        meesage TEXT
                    )''')
    conn.commit()

def run(ctx, full):
    try:
        conn = sqlite3.connect('database.db')
        verify(conn)
        cursor = conn.cursor()

        if full.startswith("at news create "):
            cnews = full[15:].strip()
            if ctx.get('username').lower().strip() not in CREATEPERMITTED:
                reply("You do not have sufficient perms")
                return
            cursor.execute("INSERT INTO news (meesage) VALUES (?)", (cnews,))
            conn.commit()
            reply("done :3")
        elif full.startswith("at news delete "):
            news_id = full[15:].strip()
            if ctx.get('username').lower().strip() not in CREATEPERMITTED:
                reply("You do not have sufficient perms")
                return
            cursor.execute("DELETE FROM news WHERE id=?", (news_id,))
            conn.commit()
            reply("done :3")
        else:

            news_id = full[8:].strip()

            if news_id:
                # Get specific news by ID
                cursor.execute("SELECT id, meesage FROM news WHERE id=?", (news_id,))
                row = cursor.fetchone()

                if row:
                    reply(f"[News #{row[0]}] {row[1]}")
                else:
                    reply("That news entry doesn't exist.")
            else:
                # Get latest news (highest ID)
                cursor.execute("SELECT id, meesage FROM news ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()

                if row:
                    reply(f"[Latest News #{row[0]}] {row[1]}")
                else:
                    reply("No news has been posted yet.")

        conn.close()

    except Exception as e:
        print(f"An error occurred while running the command: {e}")
        reply("An error occurred while running the command. Please try again later.")