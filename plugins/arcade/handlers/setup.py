import sqlite3

def setup():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
                    CREATE TABLE IF NOT EXISTS arcade (
                    user TEXT UNIQUE,
                    tokens INTEGER DEFAULT 10,
                    inventory TEXT DEFAULT {},
                    did INTEGER UNIQUE DEFAULT 0
                    )
                ''')