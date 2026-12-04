import json
import os
import sqlite3
import urllib.error
from pathlib import Path
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = str(BASE_DIR / "database.db")
CHATTERBOX_BASE_URL = os.getenv("CHATTERBOX_BASE_URL") or "https://chatterbox.orstando.com"
CHATTERBOX_TIMEOUT = int(os.getenv("CHATTERBOX_TIMEOUT") or "5")


def _normalize_base_url(base_url: Optional[str] = None) -> str:
    value = (base_url or CHATTERBOX_BASE_URL or "https://chatterbox.orstando.com").strip()
    if not value:
        return "https://chatterbox.orstando.com"
    return value.rstrip("/")


def _request_json(method: str, path: str, payload: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, base_url: Optional[str] = None) -> Dict[str, Any]:
    url = f"{_normalize_base_url(base_url)}{path}"
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    req = urllib.request.Request(url, data=body, method=method, headers=request_headers)
    try:
        with urllib.request.urlopen(req, timeout=CHATTERBOX_TIMEOUT) as response:
            data = response.read().decode("utf-8")
            try:
                return {"ok": True, "status": response.status, "data": json.loads(data)}
            except json.JSONDecodeError:
                return {"ok": True, "status": response.status, "data": data}
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="ignore")
        try:
            error_payload = json.loads(error_body)
        except json.JSONDecodeError:
            error_payload = error_body
        return {"ok": False, "status": exc.code, "error": error_payload}
    except urllib.error.URLError as exc:
        return {"ok": False, "error": str(exc.reason)}


def ping_chatterbox(base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("GET", "/api/test", base_url=base_url)


def login_chatterbox(username: str, password: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("POST", "/api/login", payload={"username": username, "password": password}, base_url=base_url)


def signup_chatterbox(username: str, password: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("POST", "/api/signup", payload={"username": username, "password": password}, base_url=base_url)


def send_chatterbox_message(token: str, room: str, content: str, platform: str = "Web", image_url: Optional[str] = None, base_url: Optional[str] = None) -> Dict[str, Any]:
    payload = {"room": room, "content": content, "platform": platform}
    if image_url:
        payload["img"] = image_url
    return _request_json("POST", "/api/chat", payload=payload, headers={"Authorization": token}, base_url=base_url)


def get_chatterbox_rooms(token: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("GET", "/api/rooms", headers={"Authorization": token}, base_url=base_url)


def get_chatterbox_online(token: str, room: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("GET", f"/api/online?room={urllib.parse.quote(room)}", headers={"Authorization": token}, base_url=base_url)


def get_chatterbox_history(token: str, room: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("GET", f"/api/history?room={urllib.parse.quote(room)}", headers={"Authorization": token}, base_url=base_url)


def get_chatterbox_is_admin(token: str, username: str, base_url: Optional[str] = None) -> Dict[str, Any]:
    return _request_json("GET", f"/api/isadmin?username={urllib.parse.quote(username)}", headers={"Authorization": token}, base_url=base_url)


def ensure_chatterbox_columns() -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(users)")
        columns = {row[1] for row in cursor.fetchall()}
        if "chatterbox_username" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN chatterbox_username TEXT")
        if "chatterbox_linked" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN chatterbox_linked INTEGER DEFAULT 0")
        if "chatterbox_token" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN chatterbox_token TEXT")
        if "chatterbox_pending_platform" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN chatterbox_pending_platform TEXT")
        if "chatterbox_pending_target" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN chatterbox_pending_target TEXT")
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()


def _is_filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def merge_profile_fields(current_profile: Optional[Dict[str, Any]], chatterbox_profile: Optional[Dict[str, Any]], prefer_chatterbox: bool = True) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}
    current = current_profile or {}
    chatterbox = chatterbox_profile or {}
    for key in set(current.keys()) | set(chatterbox.keys()):
        current_value = current.get(key)
        chatterbox_value = chatterbox.get(key)
        if key in current and key in chatterbox:
            if prefer_chatterbox:
                merged[key] = chatterbox_value if _is_filled(chatterbox_value) else current_value
            else:
                merged[key] = current_value if _is_filled(current_value) else chatterbox_value
        elif key in chatterbox:
            merged[key] = chatterbox_value
        else:
            merged[key] = current_value
    return merged


def get_profile_snapshot(cursor: sqlite3.Cursor, username: str) -> Optional[Dict[str, Any]]:
    cursor.execute(
        "SELECT bio, display, friend_code_3ds, messages_sent, chatterbox_username FROM users WHERE AUusername=? OR Discordusername=? OR chatterbox_username=?",
        (username, username, username),
    )
    row = cursor.fetchone()
    if not row:
        return None
    return {
        "bio": row[0],
        "display": row[1],
        "friend_code_3ds": row[2],
        "messages_sent": row[3],
        "chatterbox_username": row[4],
    }


def update_user_profile(cursor: sqlite3.Cursor, identity_username: str, profile: Dict[str, Any], chatterbox_username: Optional[str] = None) -> None:
    values = []
    set_clauses = []
    if "bio" in profile:
        set_clauses.append("bio=?")
        values.append(profile.get("bio"))
    if "display" in profile:
        set_clauses.append("display=?")
        values.append(profile.get("display"))
    if "friend_code_3ds" in profile:
        set_clauses.append("friend_code_3ds=?")
        values.append(profile.get("friend_code_3ds"))
    if "messages_sent" in profile:
        set_clauses.append("messages_sent=?")
        values.append(profile.get("messages_sent"))
    if chatterbox_username is not None:
        set_clauses.append("chatterbox_username=?")
        values.append(chatterbox_username)
    if set_clauses:
        set_clause = ", ".join(set_clauses)
        values.extend([identity_username, identity_username, identity_username])
        cursor.execute(
            f"UPDATE users SET {set_clause} WHERE AUusername=? OR Discordusername=? OR chatterbox_username=?",
            values,
        )
