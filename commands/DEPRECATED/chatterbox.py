from dependants.reply import reply
import sqlite3
from pathlib import Path

from dependants.chatterbox import ensure_chatterbox_columns, merge_profile_fields, ping_chatterbox, update_user_profile

DB_PATH = str(Path(__file__).resolve().parent.parent / "database.db")

COMMAND = "at link"
ARGS = True
INFO = "Link your account to Chatterbox and merge profile data"
DISPLAY = "at link <platform> <username>"


def _identity_from_row(row):
    if not row:
        return None
    if row[3]:
        return row[3]
    if row[1]:
        return row[1]
    if row[2]:
        return row[2]
    return None


def _profile_from_row(row):
    return {
        "bio": row[4],
        "display": row[5],
        "friend_code_3ds": row[6],
        "messages_sent": row[7],
        "chatterbox_username": row[3],
    }


def run(ctx, full):
    ensure_chatterbox_columns()
    username = ctx.get("username", "")
    raw = full.strip()
    if not raw.startswith(COMMAND):
        return

    parts = raw[len(COMMAND):].strip().split()
    if len(parts) < 2:
        reply("Usage: /at link <platform> <username>")
        return

    platform = parts[0].strip().lower()
    target_username = " ".join(parts[1:]).strip()

    if platform not in {"chatterbox", "cb"}:
        reply("This link command currently supports Chatterbox only.")
        return

    ping_result = ping_chatterbox()
    if not ping_result.get("ok"):
        reply("Chatterbox API is currently unavailable, but the link request will still be recorded locally.")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, AUusername, Discordusername, chatterbox_username, bio, display, friend_code_3ds, messages_sent, chatterbox_linked, chatterbox_pending_platform, chatterbox_pending_target FROM users WHERE AUusername=? OR Discordusername=? OR chatterbox_username=?",
            (username, username, username),
        )
        row = cursor.fetchone()
        if not row:
            reply("You need to register first before linking your Chatterbox account.")
            return

        current_identity = _identity_from_row(row)
        current_profile = _profile_from_row(row)
        match_row = None
        if row[9] and row[10]:
            cursor.execute(
                "SELECT id, AUusername, Discordusername, chatterbox_username, bio, display, friend_code_3ds, messages_sent FROM users WHERE id != ? AND chatterbox_pending_platform=? AND chatterbox_pending_target=?",
                (row[0], row[9], row[10]),
            )
            match_row = cursor.fetchone()
        else:
            cursor.execute(
                "SELECT id, AUusername, Discordusername, chatterbox_username, bio, display, friend_code_3ds, messages_sent FROM users WHERE id != ? AND chatterbox_pending_platform=? AND chatterbox_pending_target=?",
                (row[0], platform, target_username),
            )
            match_row = cursor.fetchone()

        if match_row:
            other_identity = _identity_from_row(match_row)
            other_profile = _profile_from_row(match_row)
            merged_profile = merge_profile_fields(current_profile, other_profile, prefer_chatterbox=True)
            update_user_profile(cursor, current_identity, merged_profile, chatterbox_username=target_username)
            update_user_profile(cursor, other_identity, merged_profile, chatterbox_username=target_username)
            cursor.execute(
                "UPDATE users SET chatterbox_linked=1, chatterbox_username=?, chatterbox_pending_platform=NULL, chatterbox_pending_target=NULL WHERE id=?",
                (target_username, row[0]),
            )
            cursor.execute(
                "UPDATE users SET chatterbox_linked=1, chatterbox_username=?, chatterbox_pending_platform=NULL, chatterbox_pending_target=NULL WHERE id=?",
                (target_username, match_row[0]),
            )
            conn.commit()
            reply(f"Accounts linked and profile data merged with Chatterbox priority for {target_username}.")
            return

        cursor.execute(
            "UPDATE users SET chatterbox_pending_platform=?, chatterbox_pending_target=? WHERE id=?",
            (platform, target_username, row[0]),
        )
        conn.commit()
        reply(f"Link request recorded for {target_username}. The other side must run the same command to complete the merge.")
    except Exception as exc:
        conn.rollback()
        reply(f"Failed to link Chatterbox account: {exc}")
    finally:
        conn.close()
