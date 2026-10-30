import sqlite3

def setup():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
                    CREATE TABLE IF NOT EXISTS gacha (
                    user TEXT PRIMARY KEY UNIQUE
                    characters TEXT DEAULT {}
                    )
                ''')