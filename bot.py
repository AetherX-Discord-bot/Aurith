import os
import sqlite3
from pathlib import Path
import threading
import time
import socket
import hashlib
import base64
from collections import defaultdict, deque
from dotenv import load_dotenv
from dependants.reply import reply, set_message_sender
from dependants.webserver import start_web
from dependants.consolechat import console_input_loop
from dependants.loader import loader
from plugins.manager import load_plugins, get_plugin_manager

# -------------------- LOAD ENV --------------------
load_dotenv()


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
    return username, password


def is_authorized_client_credentials(username, password):
    configured_username, configured_password = get_configured_credentials()
    if not configured_username or not configured_password:
        return False
    return username == configured_username and password == configured_password


# -------------------- GLOBAL VARIABLES --------------------
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "database.db")
conn = None
cursor = None
WS_HOST = os.getenv("WEBSOCKET_HOST") or os.getenv("BOT_WS_HOST") or "0.0.0.0"
WS_PORT = int(os.getenv("WEBSOCKET_PORT") or os.getenv("BOT_WS_PORT") or 7071)
REMOTE_V7_HOST = (
    os.getenv("V7_SERVER_HOST")
    or os.getenv("REMOTE_V7_HOST")
    or os.getenv("CHAT_SERVER_HOST")
    or "startendo.org"
)
REMOTE_V7_PORT = int(os.getenv("V7_SERVER_PORT") or os.getenv("REMOTE_V7_PORT") or os.getenv("CHAT_SERVER_PORT") or 7071)
REMOTE_V7_PATH = os.getenv("V7_SERVER_PATH") or os.getenv("REMOTE_V7_PATH") or "/"
REMOTE_V7_ROOM = os.getenv("V7_SERVER_ROOM") or "general"
BOT_CLIENT_MODE = os.getenv("BOT_CLIENT_MODE", "").strip().lower() in ("1", "true", "yes", "on") or bool(REMOTE_V7_HOST)
BOT_API_PORT = 7871
print("I'm gonna learn spanish now!")

CONFIG = {
    "webonly": False,
    "username": get_configured_credentials()[0] or "default_bot",
    "password": get_configured_credentials()[1] or "default_password",
}

clients = set()
room_history = defaultdict(lambda: deque(maxlen=200))
ws_server_socket = None
ws_server_thread = None
remote_v7_client = None
console_thread = None
db_lock = threading.Lock()

# Event used to control run state instead of uncontrolled while True loops
run_event = threading.Event()
# plugin_manager = get_plugin_manager()

# -------------------- COMMANDS --------------------

commands = []
commands = loader()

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
                            msg = content.strip()
                            msg = msg[1:]
                            cmd.run(ctx, msg)
                        else:
                            cmd.run(ctx)
                        return

    # Let plugins inspect and react to every message as well.
    # try:
        # plugin_manager.handle_message(content, ctx)
    # except Exception as e:
        # print(f"Plugin message handling error: {e}")


def _db_has_password_column():
    try:
        with db_lock:
            cursor.execute("PRAGMA table_info(users)")
            return any(row[1] == "password" for row in cursor.fetchall())
    except Exception:
        return False


def ensure_password_column():
    if not conn:
        return
    try:
        with db_lock:
            cursor.execute("PRAGMA table_info(users)")
            current_columns = [row[1] for row in cursor.fetchall()]
            if "password" not in current_columns:
                cursor.execute("ALTER TABLE users ADD COLUMN password TEXT")
                conn.commit()
                print("[DB] Added missing password column to users table")
    except Exception as e:
        print(f"[DB] Failed to ensure password column: {e}")


class WebSocketClient:
    def __init__(self, sock, addr):
        self.sock = sock
        self.addr = addr
        self.username = None
        self.room = "general"
        self.authenticated = False

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass

    def __repr__(self):
        return f"<WebSocketClient {self.addr} user={self.username} room={self.room} auth={self.authenticated}>"


def encode_v7(value):
    if value is None:
        return ""
    return str(value).replace("%", "%25").replace("|", "%7C").replace("\n", "%0A")


def decode_v7(value):
    if not value:
        return ""
    text = str(value)
    result = []
    i = 0
    while i < len(text):
        if text[i] == "%" and i + 2 < len(text):
            chunk = text[i + 1 : i + 3]
            if chunk == "25":
                result.append("%")
                i += 3
                continue
            if chunk == "7C":
                result.append("|")
                i += 3
                continue
            if chunk == "0A":
                result.append("\n")
                i += 3
                continue
        result.append(text[i])
        i += 1
    return "".join(result)


def _recv_exact(sock, count):
    data = b""
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            return None
        data += chunk
    return data


def send_ws_message(client, message):
    try:
        payload = message.encode("utf-8")
        header = bytearray()
        header.append(0x81)
        length = len(payload)
        if length < 126:
            header.append(length)
        elif length < 65536:
            header.append(126)
            header.extend(length.to_bytes(2, "big"))
        else:
            header.append(127)
            header.extend(length.to_bytes(8, "big"))
        client.sock.sendall(header + payload)
        return True
    except Exception as e:
        print(f"[WS] Failed to send to {client.addr}: {e}")
        return False


def _send_ws_client_message(sock, message):
    try:
        payload = message.encode("utf-8")
        header = bytearray()
        header.append(0x81)
        length = len(payload)
        mask = os.urandom(4)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(length.to_bytes(2, "big"))
        else:
            header.append(0x80 | 127)
            header.extend(length.to_bytes(8, "big"))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        sock.sendall(header + masked)
        return True
    except Exception as e:
        print(f"[V7 CLIENT] Failed to send websocket frame: {e}")
        return False


def ws_send_v7(client, fields):
    raw = "|".join(encode_v7(v) for v in fields) + "|\n"
    return send_ws_message(client, raw)


class RemoteV7Client:
    def __init__(self, host, port, path, room, username, password, protocol="tcp"):
        self.host = host
        self.port = port
        self.path = path
        self.room = room or "general"
        self.username = username
        self.password = password
        self.protocol = (protocol or "tcp").lower()
        self.sock = None
        self.running = False
        self.thread = None
        self.server_name = None
        self.login_attempted = False
        self.register_attempted = False

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)
            self.sock.connect((self.host, self.port))
            if self.protocol == "websocket":
                self.perform_handshake()
            else:
                self._read_initial_server_greeting()
            self.running = True
            self.thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.thread.start()
            self.login()
            return True
        except Exception as e:
            print(f"[V7 CLIENT] Connect failed: {e}")
            self.disconnect()
            return False

    def _read_initial_server_greeting(self):
        try:
            greeting = b""
            while b"\n" not in greeting:
                chunk = self.sock.recv(1024)
                if not chunk:
                    return
                greeting += chunk
                if len(greeting) > 8192:
                    return
            if not greeting.strip():
                return
        except socket.timeout:
            return

    def perform_handshake(self):
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        )
        self.sock.sendall(request.encode("utf-8"))
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = self.sock.recv(1024)
            if not chunk:
                raise RuntimeError("Handshake failed: no response")
            response += chunk
            if len(response) > 8192:
                raise RuntimeError("Handshake failed: response too large")
        status_line = response.decode("utf-8", errors="ignore").splitlines()[0]
        if "101" not in status_line:
            raise RuntimeError(f"Handshake failed: {status_line}")

    def send_v7(self, fields):
        if not self.running or not self.sock:
            return False
        raw = "|".join(encode_v7(v) for v in fields) + "|\n"
        if self.protocol == "websocket":
            return _send_ws_client_message(self.sock, raw)
        try:
            self.sock.sendall(raw.encode("utf-8"))
            return True
        except Exception as e:
            print(f"[V7 CLIENT] Failed to send plain V7 frame: {e}")
            return False

    def login(self):
        if self.sock:
            self.send_v7(["login", self.username, self.password])
            self.login_attempted = True

    def send_text_message(self, text):
        if not text:
            return False
        return self.send_v7(["msg", text])

    def _receive_loop(self):
        try:
            while self.running:
                if self.protocol == "websocket":
                    raw = _receive_ws_text_from_socket(self.sock, f"{self.host}:{self.port}")
                else:
                    raw = _receive_plain_v7_line(self.sock, f"{self.host}:{self.port}")
                if raw is None:
                    break
                if raw == "":
                    continue
                for line in raw.strip().split("\n"):
                    if line.strip():
                        self._handle_server_command(line.strip())
        finally:
            self.disconnect()

    def _handle_server_command(self, raw_command):
        parts = raw_command.split("|")
        if parts and parts[-1] == "":
            parts = parts[:-1]
        if not parts:
            return
        command = decode_v7(parts[0]).strip().lower()
        args = [decode_v7(p) for p in parts[1:]]
        print(f"[V7 CLIENT] Received {command} args={args}")
        if command == "hello":
            self.server_name = args[1] if len(args) > 1 else None
        elif command == "ok":
            if args and args[0] == "register":
                print("[V7 CLIENT] Registered successfully, attempting login")
                self.send_v7(["login", self.username, self.password])
            elif args and args[0] == "login":
                print("[V7 CLIENT] Logged in successfully")
                self.send_v7(["join", self.room])
                self.send_v7(["history"])
            else:
                print(f"[V7 CLIENT] Server OK: {args}")
        elif command == "err":
            error_code = args[0] if args else "unknown"
            print(f"[V7 CLIENT] Server error: {error_code} {args[1:] if len(args) > 1 else ''}")
            if error_code == "bad_login" and not self.register_attempted:
                self.register_attempted = True
                print("[V7 CLIENT] Login rejected by the server; the official client must use the configured .env credentials only")
        elif command == "msg":
            if len(args) < 2:
                return
            author, message = args[0], args[1]
            if author == self.username:
                return
            handle_message(message, ctx={"username": author, "platform": "V7", "receiver": self.username})
        elif command == "rules":
            print(f"[V7 CLIENT] Server rules: {args}")
        else:
            print(f"[V7 CLIENT] Unhandled server command: {command} {args}")

    def disconnect(self):
        self.running = False
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


def _receive_plain_v7_line(sock, addr=None):
    try:
        data = b""
        while b"\n" not in data:
            chunk = sock.recv(4096)
            if not chunk:
                return None
            data += chunk
        return data.decode("utf-8", errors="ignore")
    except socket.timeout:
        return ""
    except Exception as e:
        print(f"[V7 CLIENT] Receive error from {addr}: {e}")
        return None


def _receive_ws_text_from_socket(sock, addr=None):
    try:
        header = _recv_exact(sock, 2)
        if not header:
            return None
        opcode = header[0] & 0x0F
        masked = header[1] >> 7
        length = header[1] & 0x7F
        if length == 126:
            extended = _recv_exact(sock, 2)
            if extended is None:
                return None
            length = int.from_bytes(extended, "big")
        elif length == 127:
            extended = _recv_exact(sock, 8)
            if extended is None:
                return None
            length = int.from_bytes(extended, "big")
        mask = _recv_exact(sock, 4) if masked else None
        if mask is None and masked:
            return None
        payload = _recv_exact(sock, length) if length else b""
        if payload is None:
            return None
        if masked and mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        if opcode == 8:
            return None
        if opcode != 1:
            return ""
        return payload.decode("utf-8", errors="ignore")
    except socket.timeout:
        return ""
    except Exception as e:
        print(f"[V7 CLIENT] Receive error from {addr}: {e}")
        return None


def broadcast_message(text, author="Aurith", room=None):
    if not text:
        return
    print(f"[WS] Broadcasting message in room={room or 'all'} from={author}: {text}")
    for client in list(clients):
        if room is not None and client.room != room:
            continue
        if client.authenticated:
            if not ws_send_v7(client, ["msg", author, text]):
                remove_client(client)


def remove_client(client):
    if client in clients:
        clients.discard(client)
    try:
        client.close()
    except Exception:
        pass


def _handle_join(client, args):
    if not client.authenticated:
        ws_send_v7(client, ["err", "Not authenticated"])
        return
    room_name = args[0].strip() if args else ""
    if not room_name:
        room_name = "general"
    client.room = room_name
    ws_send_v7(client, ["ok", "join"])
    broadcast_message(f"{client.username} joined {room_name}", "Server", room_name)


def _handle_history(client):
    if not client.authenticated:
        ws_send_v7(client, ["err", "Not authenticated"])
        return
    for author, message in list(room_history.get(client.room, [])):
        ws_send_v7(client, ["msg", author, message])


def _handle_msg(client, args):
    if not client.authenticated:
        ws_send_v7(client, ["err", "Not authenticated"])
        return
    if not args or not args[0].strip():
        ws_send_v7(client, ["err", "Message cannot be empty"])
        return
    message = args[0]
    print(f"[WS] Message from {client.username} in room={client.room}: {message}")
    room_history[client.room].append((client.username, message))
    handle_message(message, ctx={"username": client.username, "platform": "V7", "receiver": None})
    broadcast_message(message, client.username, client.room)


def _handle_v7_command(client, raw_command):
    parts = raw_command.split("|")
    if parts and parts[-1] == "":
        parts = parts[:-1]
    if not parts:
        return
    command = decode_v7(parts[0]).strip().lower()
    args = [decode_v7(p) for p in parts[1:]]
    print(f"[WS] Received command from {client.addr}: {command} args={args}")
    if command == "join":
        _handle_join(client, args)
    elif command == "history":
        _handle_history(client)
    elif command == "msg":
        _handle_msg(client, args)
    else:
        ws_send_v7(client, ["err", f"Unknown command: {command}"])


def _receive_ws_text(client):
    try:
        header = _recv_exact(client.sock, 2)
        if not header:
            return None
        opcode = header[0] & 0x0F
        masked = header[1] >> 7
        length = header[1] & 0x7F
        if length == 126:
            extended = _recv_exact(client.sock, 2)
            if extended is None:
                return None
            length = int.from_bytes(extended, "big")
        elif length == 127:
            extended = _recv_exact(client.sock, 8)
            if extended is None:
                return None
            length = int.from_bytes(extended, "big")
        mask = _recv_exact(client.sock, 4) if masked else None
        if mask is None and masked:
            return None
        payload = _recv_exact(client.sock, length) if length else b""
        if payload is None:
            return None
        if masked and mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        if opcode == 8:
            return None
        if opcode != 1:
            return ""
        return payload.decode("utf-8", errors="ignore")
    except socket.timeout:
        return ""
    except Exception as e:
        print(f"[WS] Receive error from {client.addr}: {e}")
        return None


def perform_ws_handshake(sock):
    request = b""
    while b"\r\n\r\n" not in request:
        chunk = sock.recv(1024)
        if not chunk:
            return False
        request += chunk
        if len(request) > 8192:
            return False
    request_text = request.decode("utf-8", errors="ignore")
    headers = {}
    for line in request_text.split("\r\n")[1:]:
        if ": " in line:
            key, value = line.split(": ", 1)
            headers[key.lower()] = value.strip()
    key = headers.get("sec-websocket-key")
    if not key:
        return False
    accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode("utf-8")
    response = (
        "HTTP/1.1 101 Switching Protocols\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
    )
    sock.sendall(response.encode("utf-8"))
    return True


def _ws_client_loop(client):
    try:
        while run_event.is_set():
            raw = _receive_ws_text(client)
            if raw is None:
                break
            if raw == "":
                continue
            for line in raw.strip().split("\n"):
                if line.strip():
                    _handle_v7_command(client, line.strip())
    finally:
        remove_client(client)


def _ws_accept_loop():
    print(f"[WS] Listening on port {WS_PORT}")
    while run_event.is_set():
        try:
            conn, addr = ws_server_socket.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        print(f"[WS] Connection received from {addr}")
        conn.settimeout(1.0)
        if not perform_ws_handshake(conn):
            conn.close()
            continue
        client = WebSocketClient(conn, addr)
        clients.add(client)
        ws_send_v7(client, ["hello", "v7", "Aurith"])
        threading.Thread(target=_ws_client_loop, args=(client,), daemon=True).start()


def start_websocket_server():
    global ws_server_socket, ws_server_thread
    ws_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    ws_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ws_server_socket.bind((WS_HOST, WS_PORT))
    ws_server_socket.listen(5)
    ws_server_socket.settimeout(1.0)
    ws_server_thread = threading.Thread(target=_ws_accept_loop, daemon=True)
    ws_server_thread.start()
    return ws_server_thread

# -------------------- BOT START --------------------
def start_bot():
    print("Starting bot...")

    global conn, cursor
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
                        user_token TEXT UNIQUE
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
    ensure_password_column()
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

    try:
        plugin_manager = load_plugins()
        print("Loaded and started plugins:", plugin_manager.get_available_plugins())
    except Exception as e:
        print(f"Failed to load plugins: {e}")

    global remote_v7_client
    console_thread = threading.Thread(target=console_input_loop, args=(run_event,), daemon=True)
    console_thread.start()

    if BOT_CLIENT_MODE:
        if not REMOTE_V7_HOST:
            print("[V7 CLIENT] Remote V7 host is not configured. Set V7_SERVER_HOST or BOT_CLIENT_MODE to false.")
            run_event.clear()
            return
        configured_username, configured_password = get_configured_credentials()
        if not configured_username or not configured_password:
            print("[V7 CLIENT] Missing BOT_USERNAME/BOT_PASSWORD in the environment. The official client cannot start without them.")
            run_event.clear()
            return
        print(f"[V7 CLIENT] Connecting to {REMOTE_V7_HOST}:{REMOTE_V7_PORT}{REMOTE_V7_PATH} as {configured_username}")
        remote_v7_client = RemoteV7Client(
            REMOTE_V7_HOST,
            REMOTE_V7_PORT,
            REMOTE_V7_PATH,
            REMOTE_V7_ROOM,
            configured_username,
            configured_password,
            protocol=os.getenv("V7_PROTOCOL", "tcp").strip().lower() or "tcp",
        )
        if not remote_v7_client.connect():
            print("[V7 CLIENT] Remote connection failed")
            run_event.clear()
            return
        set_message_sender(lambda text, alias=1: remote_v7_client.send_text_message(text))
        print(f"[V7 CLIENT] Connected and acting as user {configured_username}")
    else:
        try:
            start_websocket_server()
            set_message_sender(lambda text, alias=1: broadcast_message(text, author=CONFIG.get("username") or "Aurith"))
            print(f"WebSocket server started on port {WS_PORT}")
        except Exception as e:
            print(f"Failed to start WebSocket server: {e}")
            run_event.clear()
            return

    try:
        while run_event.is_set():
            time.sleep(1)
    except KeyboardInterrupt:
        run_event.clear()
        print("\n[SHUTDOWN] Keyboard interrupt received")
    finally:
        print("[SHUTDOWN] Cleaning up resources...")
        for client in list(clients):
            remove_client(client)
        try:
            if ws_server_socket:
                ws_server_socket.close()
                print("[SHUTDOWN] WebSocket server socket closed")
        except Exception as e:
            print(f"[SHUTDOWN] Error closing websocket server: {e}")
        try:
            web.join(timeout=5.0)
            print("[SHUTDOWN] Web server stopped")
        except Exception as e:
            print(f"[SHUTDOWN] Error stopping web server: {e}")
        if remote_v7_client:
            try:
                remote_v7_client.disconnect()
                print("[SHUTDOWN] Remote V7 client disconnected")
            except Exception as e:
                print(f"[SHUTDOWN] Error disconnecting remote V7 client: {e}")
        try:
            console_thread.join(timeout=5.0)
            print("[SHUTDOWN] Console thread stopped")
        except Exception as e:
            print(f"[SHUTDOWN] Error stopping console thread: {e}")
        try:
            conn.close()
            print("[SHUTDOWN] Database connection closed")
        except Exception as e:
            print(f"[SHUTDOWN] Error closing database: {e}")
        print("[SHUTDOWN] Aurith has shut down.")

if __name__ == "__main__":
    start_bot()