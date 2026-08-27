from dependants.reply import reply
import sqlite3

COMMAND = "at usage"
INFO = "Shows the usage comparison between different bots."

def verify(conn):
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS usage (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        bot_name TEXT,
                        usage_count INTEGER
                    )''')
    conn.commit()

def run(ctx):
    conn = sqlite3.connect('database.db')
    verify(conn)
    cursor = conn.cursor()
    cursor.execute("SELECT bot_name, usage_count FROM usage")
    rows = cursor.fetchall()
    if rows:
        whattoreply = "**Bot Usage Comparison:**"
        for bot_name, usage_count in rows:
            whattoreply += f"\n{bot_name}: {usage_count} uses"
        # compare usage counts and provide insights
        if len(rows) > 1:
            sorted_bots = sorted(rows, key=lambda x: x[1], reverse=True)
            most_used = sorted_bots[0]
            least_used = sorted_bots[-1]
            whattoreply = "**Bot Usage Insights:**"
            whattoreply += f"\nThe most used bot is {most_used[0]} with {most_used[1]} uses."
            whattoreply += f"\nThe least used bot is {least_used[0]} with {least_used[1]} uses."
        reply(whattoreply)
    else:
        reply("No usage data available yet.")
