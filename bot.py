
import os
import sqlite3
from pathlib import Path
import threading
import time
import socket
import hashlib
import base64
from dependants.wsmanager import get_connection
import asyncio
from collections import defaultdict, deque
from dotenv import load_dotenv
from dependants.reply import reply
from dependants.webserver import start_web
from dependants.consolechat import console_input_loop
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
        or ""
    ).strip()
    print("Gay sex1")
    return username, password

CONFIG = {
    "webonly": False,
    "username": get_configured_credentials()[0] or "default_bot",
    "password": get_configured_credentials()[1] or "default_password",
    "server": "startendo.org:7071",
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

    # try:
        # plugin_manager.handle_message(content, ctx)
    # except Exception as e:
        # print(f"Plugin message handling error: {e}")

# -------------------- BOT START --------------------
async def start_bot():
    print("Starting bot...")

    global conn, cursor
    ws = await get_connection()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        AUusername TEXT UNIQUE,
                        Discordusername TEXT UNIQUE,
                        bio TEXT,
                        friend_code_3ds INTEGER,
                        messages_sent INTEGER DEFAULT 0,
                        display TEXT,
                        badges TEXT DEFAULT '',
                        email TEXT,
                        can_assign_badges INTEGER DEFAULT 0,
                        owner BOOLEAN DEFAULT 0,
                        pointless_hexadecimal TEXT UNIQUE,
                        banned BOOLEAN DEFAULT 0,
                        read_only BOOLEAN DEFAULT 0,
                        user_token TEXT UNIQUE,
                        resgistered BOOLEAN DEFAULT 0,
                        illegalsinmyyard BOOLEAN DEFAULT 0
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS tokens (
                        TOKEN TEXT PRIMARY KEY UNIQUE,
                        developer TEXT UNIQUE,
                        bypass_rate_limit INTEGER DEFAULT 0,
                        write INTEGER DEFAULT 0,
                        read_email INTEGER DEFAULT 0,
                        last_used INTEGER DEFAULT 0
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS internalsettings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        setting_name TEXT UNIQUE,
                        setting_value TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS pokemen (
                        staff TEXT UNIQUE,
                        rarity integer,
                        description TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS pokemen_inventory (
                        user TEXT UNIQUE,
                        staff TEXT DEFAULT '{}',
                        last_hunt INTEGER DEFAULT 0
                    )''')

    conn.commit()
    web = start_web()
    if CONFIG.get("webonly"):
        await reply("Aurith is online in web-only mode!", CONFIG)
        print("Web server running (web-only mode). Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            await reply("Aurith shutting down (web-only mode)", CONFIG)
        return

    # -------------------- THREADS --------------------
    run_event.set()

    try:
        await ws.send(f"login|{CONFIG.get('username')}|{CONFIG.get('password')}|\n")
        await ws.send("join|general|\n")
        #await ws.send("msg|I'm online|\n")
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
    
    print("Restarting soon")
    time.sleep(60)
    return

if __name__ == "__main__":
    asyncio.run(start_bot())