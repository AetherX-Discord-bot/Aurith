import os
import importlib
import sqlite3
import threading
import time
import socket
import re
import requests
from dotenv import load_dotenv
from dependants.reply import reply
from dependants.webserver import start_web
from dependants.consolechat import console_input_loop
from dependants.request import send_request
from dependants.loader import loader
from plugins.manager import load_plugins, get_plugin_manager

# -------------------- LOAD ENV --------------------
load_dotenv()

# -------------------- GLOBAL VARIABLES --------------------
conn = None
cursor = None
socket_thread = None

IP = "104.236.25.60"
API_URL = f"http://{IP}:3072/api"
TCP_PORT = 4040
BOT_API_PORT = 7871
print("I'm gonna learn spanish now!")

V6_HOST = os.getenv("V6_HOST") or os.getenv("v6_host") or "104.236.25.60"
V6_API_PORT = int(os.getenv("V6_API_PORT") or os.getenv("v6_api_port") or 6767)
V6_SOCKET_PORT = int(os.getenv("V6_SOCKET_PORT") or os.getenv("v6_socket_port") or 3033)
V6_API_URL = os.getenv("V6_API_URL") or os.getenv("v6_api_url") or f"http://{V6_HOST}:{V6_API_PORT}/api"
socket_url = os.getenv("V6_SOCKET_URL") or os.getenv("v6_socket_url") or V6_API_URL

CONFIG = {
    "webonly": False,
    "username": os.getenv("username") or os.getenv("USERNAME") or "default_bot",
    "password": os.getenv("password") or os.getenv("PASSWORD") or "default_password",
    "owner": os.getenv("owner") or os.getenv("OWNER") or None,
    "alias": os.getenv("t2") or os.getenv("T2") or None,
    "extra_password": os.getenv("extrapass") or os.getenv("EXTRAPASS") or None,
    "v6_api": str(os.getenv("v6_api") or os.getenv("V6_API") or "false").lower() in ("1", "true", "yes", "y")
}

# Event used to control run state instead of uncontrolled while True loops
run_event = threading.Event()
plugin_manager = get_plugin_manager()

# -------------------- COMMANDS --------------------

commands = []
commands = loader()
print(commands)

def handle_message(content, ctx):
    msg = content.lower().strip()
    if msg.startswith("/"):
        msg = msg[1:]
        for cmd in commands:
            triggers = getattr(cmd, "COMMANDS", [getattr(cmd, "COMMAND", None)])
            if triggers:
                for trigger in triggers:
                    if msg.startswith(trigger): 
                        if getattr(cmd, "ARGS", False):
                            cmd.run(ctx, msg)
                        else:
                            cmd.run(ctx)
                        return

    # Let plugins inspect and react to every message as well.
    try:
        plugin_manager.handle_message(content, ctx)
    except Exception as e:
        print(f"Plugin message handling error: {e}")


def message_callback(msg):
    print(f"[V6 SOCKET] {msg}")
    if not msg:
        return

    parts = msg.split(":", 1)
    if len(parts) < 2:
        return

    source = parts[0].strip()
    content = parts[1].strip()
    if source == CONFIG["username"]:
        return

    handle_message(content, ctx={"username": source, "platform": "V6", "receiver": None})


def _connect_with_retry(host, port, name, timeout=5.0, retry_delay=5.0):
    while run_event.is_set():
        s = None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.settimeout(timeout)
            s.connect((host, port))
            s.settimeout(1.0)
            print(f"{name} connected successfully")
            return s
        except Exception as e:
            print(f"{name} connection failed: {e}; retrying in {retry_delay}s")
            try:
                if s:
                    s.close()
            except Exception:
                pass
            time.sleep(retry_delay)
    return None


def start_socket():
    global socket_thread
    hostname = socket_url.replace("http://", "").replace("https://", "").replace("/api", "")
    if ":" in hostname:
        hostname = hostname.split(":")[0]

    s = _connect_with_retry(hostname, V6_SOCKET_PORT, "V6 socket")
    if not s:
        return

    try:
        while run_event.is_set():
            try:
                data = s.recv(1024)
            except socket.timeout:
                continue
            except Exception as e:
                print(f"V6 socket receive failed: {e}")
                break

            if not data:
                continue

            decoded = data.decode("utf-8", errors="ignore")
            parts = decoded.split("|")
            if len(parts) >= 2:
                msg = f"{parts[0]}: {parts[1]}"
                message_callback(msg)
            else:
                print(f"Unexpected V6 socket payload: {decoded}")
    finally:
        try:
            s.close()
        except Exception:
            pass

# -------------------- BOT START --------------------
def start_bot():
    print("Starting bot...")
    send_request({"cmd": "CONNECT", "version": "1.0", "platform": "BOT"})
    send_request({"cmd": "LOGINACC", "username": CONFIG["username"], "password": CONFIG["password"]})

    global conn, cursor
    conn = sqlite3.connect('database.db')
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
                        read_only BOOLEAN DEFAULT 0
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
        reply("Aurith is online in web-only mode!", CONFIG)
        print("Web server running (web-only mode). Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            reply("Aurith shutting down (web-only mode)", CONFIG)
        return

    # -------------------- THREADS --------------------
    run_event.set()
    global socket_thread

    if CONFIG.get("v6_api"):
        try:
            import v6.requests as v6_requests

            def _v6_login_or_create(username, password, slot, label):
                if not username or not password:
                    return None

                def _extract_token(resp):
                    if not resp or not resp.ok or not resp.text:
                        return None
                    return resp.text.split("|")[0]

                response = v6_requests.v6send_request(f"{username}|{password}", "login")
                token_text = _extract_token(response)
                if token_text:
                    v6_requests.settoken(token_text, pocki2=slot)
                    print(f"V6 {label} login succeeded")
                    return token_text

                print(f"V6 {label} login failed, attempting signup")
                signup_response = v6_requests.v6send_request(f"{username}|{password}", "signup")
                token_text = _extract_token(signup_response)
                if token_text:
                    v6_requests.settoken(token_text, pocki2=slot)
                    print(f"V6 {label} signup succeeded")
                    return token_text

                print(f"V6 {label} signup failed")
                return None

            _v6_login_or_create(CONFIG.get("username"), CONFIG.get("password"), 1, "bot")
            _v6_login_or_create(CONFIG.get("owner"), CONFIG.get("extra_password"), 2, "owner")
            _v6_login_or_create(CONFIG.get("alias"), CONFIG.get("extra_password"), 3, "alias")

            socket_thread = threading.Thread(target=start_socket, daemon=True)
            socket_thread.start()
            print("V6 socket thread started")
        except Exception as e:
            print(f"Failed to initialize V6 support: {e}")

    try:
        load_plugins()
        print("Loaded and started plugins:", plugin_manager.get_available_plugins())
    except Exception as e:
        print(f"Failed to load plugins: {e}")

    threading.Thread(target=console_input_loop, args=(run_event,), daemon=True).start()

    # -------------------- TCP CONNECTION --------------------
    s = _connect_with_retry(IP, TCP_PORT, "TCP server")
    if not s:
        print("Failed to connect to TCP server; aborting chat loop")
        return

    try:
        while run_event.is_set():
            try:
                data = s.recv(4096)
                if not data:
                    break
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Socket error: {e}")
                break

            raw_msg = data.decode("utf-8", errors="ignore").strip()
            print(f"[CHAT] {raw_msg}")

            # -------------------- MESSAGE PARSING --------------------
            message_type = "CHAT"
            receiver = None
            platform = None
            username = CONFIG["username"]
            content = raw_msg

            # new format: CHAT|TAG|USERNAME|MESSAGE or DM|RECEIVER|TAG|USERNAME|MESSAGE
            if raw_msg.startswith("CHAT|") or raw_msg.startswith("DM|"):
                parts = raw_msg.split("|")
                if raw_msg.startswith("DM|") and len(parts) >= 5:
                    message_type = "DM"
                    receiver = parts[1]
                    platform = parts[2]
                    username = parts[3]
                    content = "|".join(parts[4:])
                elif raw_msg.startswith("CHAT|") and len(parts) >= 4:
                    message_type = "CHAT"
                    platform = parts[1]
                    username = parts[2]
                    content = "|".join(parts[3:])
            else:
                # legacy parsing
                parts = raw_msg.split(": ")
                if len(parts) >= 2:
                    content = parts[-1].strip("'")
                    candidate = parts[-2].strip().replace('<','').replace('>','')
                    tokens = re.split(r'[\s\(\)\[\]\{\}]+', candidate)
                    username = next((t for t in reversed(tokens) if t), CONFIG["username"])
                    try:
                        platform_match = re.search(r'\(([^)]+)\)', parts[-2])
                        if platform_match:
                            platform_type = platform_match.group(1).strip().lower()
                            if platform_type == "discord":
                                platform = "Discord"
                            elif platform_type in ("wiiu", "wii u"):
                                platform = "Wii U"
                            else:
                                platform = platform_type
                    except Exception:
                        platform = None

            # skip messages from self
            if username == CONFIG["username"]:
                if platform not in ('Discord', 'Fluxer'):
                    try:
                        exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
                        if exists:
                            cursor.execute("UPDATE users SET messages_sent = messages_sent + 1 WHERE AUusername=?", (username,))
                            conn.commit()
                    except Exception as e:
                        print(f"Failed to update message count for self: {e}")
                continue

            # only process DM if bot is receiver
            if message_type == "DM" and receiver != CONFIG["username"]:
                continue

            # -------------------- DISPATCH --------------------
            handle_message(content, ctx={"username": username, "platform": platform, "receiver": receiver})
    except KeyboardInterrupt:
        run_event.clear()
        print("\nShutting down...")
        # reply("Aurith is shutting down, likely to restart")
    finally:
        try:
            stop_event.set()
            web.join()
            thread.join()
            s.close()
        except Exception:
            pass
        try:
            conn.close()
        except Exception:
            pass
        print("Aurith has shut down.")

if __name__ == "__main__":
    start_bot()