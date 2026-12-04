import time
start = time.perf_counter()

import os
import sqlite3
from pathlib import Path
import threading
import socket
import hashlib
import base64
from dependants.wsmanager import get_connection, close_connection
import asyncio
from collections import defaultdict, deque
from dotenv import load_dotenv
from dependants.reply import reply
from dependants.loader import loader
from plugins.manager import load_plugins, get_plugin_manager

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "database.db")
conn = None
cursor = None

def get_configured_credentials():
    username = (
        os.getenv("BOT_USERNAME")
        or os.getenv("BOT_USER")
        or os.getenv("username")
        or os.getenv("USERNAME")
        or ""
    ).strip()
    password = (
        os.getenv("BOT_PASSWORD")
        or os.getenv("BOT_PASS")
        or os.getenv("password")
        or os.getenv("PASSWORD")
        or "" #DO NOT HARDCODE UNLESS YOU TRUELY ARE A LAZY PERSON
    ).strip()
    print("Gay sex1")
    return username, password

CONFIG = {
    "webonly": False, #I will set it to true again when Startendo removes the server again... hopefully i keep it like that and this itch that i cant scratch goes away.
    "username": get_configured_credentials()[0] or "default_bot",
    "password": get_configured_credentials()[1] or "default_password",
    "server": "chatterbox.aurith.net:80", # CHANGE TO YOUR OWN SERVER OR CONTACT ME TO HOST ANOTHER INSTANCE OF THE BOT, this is a proxy for AUC, the actual server is at startendo.org:7071
}

console_thread = None
db_lock = threading.Lock()

run_event = threading.Event()
plugin_manager = get_plugin_manager()

# ------------------ Message ITEMS -----------------

def dissectmessage(originalmessage, type=1):
    parts = originalmessage.split("|")
    if type == 1:
        ctx = {
            "type": parts[0],
            "username": parts[1],
            "message": parts[2],
        }
        return ctx
    elif type == 2:
        ctx = {
            "type": parts[0],
            "server": parts[2],
            "version": parts[1],
        }
        return ctx
    elif type == 3:
        ctx = {
            "type": "ERROR",
            "code": parts[1],
        }
    else:
        return parts

# -------------------- COMMANDS --------------------

commands = []
commands = loader()

async def handle_message(content, ctx):
    msg = content.lower().strip()
    if msg.startswith("/"):
        msg = msg[1:]
        for cmd in commands:
            triggers = getattr(cmd, "COMMANDS", [getattr(cmd, "COMMAND", None)])
            if triggers:
                for trigger in triggers:
                    if msg.startswith(trigger): 
                        if getattr(cmd, "ARGS", False):
                            msg = content.strip()
                            msg = msg[1:]
                            await cmd.run(ctx, msg)
                        else:
                            await cmd.run(ctx)
                        return

    try:
        plugin_manager.handle_message(content, ctx)
    except Exception as e:
        print(f"Plugin message handling error: {e}")

# -------------------- BOT START --------------------
async def start_bot():
    start2 = time.perf_counter()
    print("Starting bot...")

    global conn, cursor, plugin_manager, start
    start3 = time.perf_counter()
    plugin_manager = load_plugins()
    end3 = time.perf_counter()
    start4 = time.perf_counter()
    if CONFIG["webonly"]:
        while True:
            time.sleep(1)
    ws = await get_connection()
    end4 = time.perf_counter()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS internalsettings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        setting_name TEXT UNIQUE,
                        setting_value TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS trustedservers (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        serverip TEXT UNIQUE,
                        trustingusers TEXT
                    )''')

    conn.commit()

    # -------------------- THREADS --------------------
    run_event.set()

    try:
        start5 = time.perf_counter()
        await ws.send(f"login|{CONFIG.get('username')}|{CONFIG.get('password')}|\n")
        end5 = time.perf_counter()
        start6 = time.perf_counter()
        await ws.send("join|general|\n")
        await ws.send("platform|Bot|\n")
        #await ws.send("msg|I'm online|\n")
        end6 = time.perf_counter()
        print(f"""
            It took {round((time.perf_counter() - start) * 1000, 3)} MS to start completely:
            It took {round((time.perf_counter() - start2) * 1000, 3)} MS to start from the beginning of the function
            It took {round((end3 - start3) * 1000, 3)} MS for the plugins to start
            It took {round((end4 - start4) * 1000, 3)} MS for the connection to be established
            It took {round((end5 - start5) * 1000, 3)} MS to login
            It took {round((end6 - start6) * 1000, 3)} MS to join the channel
        """)
        while True:
            gubbi = await ws.recv()
            if gubbi.startswith("msg"):
                ctx = dissectmessage(gubbi)
                if ctx:
                    print(f"{ctx.get('username')}: {ctx.get('message')}")
                    exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (ctx.get('username'),)).fetchone()
                    if not exists:
                        cursor.execute("INSERT INTO users (AUusername) VALUES (?)", (ctx.get('username'),))
                        conn.commit()
                    await handle_message(ctx.get("message"), ctx)
            elif gubbi.startswith("hello"):
                ctx = dissectmessage(gubbi, 2)
                print(f"Connected to server {ctx.get('server')} running version {ctx.get('version')}")
            elif gubbi.startswith("err"):
                ctx = dissectmessage(gubbi, 3)
                print(f"ERROR {ctx.get('code')}")
            elif gubbi.startswith("ok"):
                print()
            else:
                print("Unknown")
                print(gubbi)
    except ConnectionRefusedError:
        print("Could not connect to server. Is it running?")
    except KeyboardInterrupt:
        await close_connection()
        print("CTRL+C was pressed")

if __name__ == "__main__":
    asyncio.run(start_bot())
