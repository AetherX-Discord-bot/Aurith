import asyncio
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from dependants.reply import reply
from .handlers.userchecker import check_user


DB_PATH = str(Path(__file__).resolve().parents[2] / "database.db")
_COMMAND_NAME = re.compile(r"[A-Za-z0-9_-]{1,32}\Z")


def start():
    """Create the custom commands table before the plugin handles messages."""
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS custom_commands (
                name TEXT PRIMARY KEY COLLATE NOCASE,
                response TEXT NOT NULL,
                created_by TEXT NOT NULL COLLATE NOCASE
            )
            """
        )


def _authorized_user(ctx):
    user = check_user(ctx.get("username"))
    if not user:
        asyncio.create_task(
            reply("You need an account with Aurith first, please run /register to do so!")
        )
        return False
    if user.get("banned"):
        asyncio.create_task(reply("You are banned from Aurith"))
        return False
    return True


def _handle_management(content, ctx):
    parts = content.strip().split(maxsplit=3)
    if not _authorized_user(ctx):
        return

    if len(parts) < 2 or parts[1].lower() == "help":
        asyncio.create_task(
            reply("Use /custom add <name> <response>, /custom delete <name>, or /custom list.")
        )
        return

    action = parts[1].lower()
    if action == "add":
        if (
            len(parts) != 4
            or not _COMMAND_NAME.fullmatch(parts[2])
            or not parts[3].strip()
        ):
            asyncio.create_task(
                reply("Use /custom add <name> <response> with a 1-32 character name.")
            )
            return

        with closing(sqlite3.connect(DB_PATH)) as conn, conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO custom_commands (name, response, created_by) VALUES (?, ?, ?)",
                (parts[2].lower(), parts[3], ctx.get("username") or ""),
            )
            created = cursor.rowcount == 1
        if created:
            asyncio.create_task(reply(f"Custom command !{parts[2].lower()} created."))
        else:
            asyncio.create_task(reply("That custom command already exists."))
        return

    if action == "delete":
        if len(parts) != 3 or not _COMMAND_NAME.fullmatch(parts[2]):
            asyncio.create_task(reply("Use /custom delete <name>."))
            return

        with closing(sqlite3.connect(DB_PATH)) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM custom_commands WHERE name = ? AND created_by = ?",
                (parts[2].lower(), ctx.get("username") or ""),
            )
            deleted = cursor.rowcount == 1
        if deleted:
            asyncio.create_task(reply(f"Custom command !{parts[2].lower()} deleted."))
        else:
            asyncio.create_task(reply("That command does not exist or you did not create it."))
        return

    if action == "list" and len(parts) == 2:
        with closing(sqlite3.connect(DB_PATH)) as conn, conn:
            rows = conn.execute(
                "SELECT name FROM custom_commands ORDER BY name"
            ).fetchall()
        if rows:
            names = ", ".join(f"!{row[0]}" for row in rows)
            asyncio.create_task(reply(f"Custom commands: {names}"))
        else:
            asyncio.create_task(reply("There are no custom commands yet."))
        return

    asyncio.create_task(
        reply("Use /custom add <name> <response>, /custom delete <name>, or /custom list.")
    )


def handle_message(content, ctx):
    message = content.strip()
    if message.lower() == "/custom" or message.lower().startswith("/custom "):
        _handle_management(message, ctx)
        return

    if not message.startswith("!"):
        return

    command_name = message[1:].split(maxsplit=1)[0].lower()
    if not _COMMAND_NAME.fullmatch(command_name):
        return

    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        row = conn.execute(
            "SELECT response FROM custom_commands WHERE name = ?", (command_name,)
        ).fetchone()
    if row is None:
        return

    if _authorized_user(ctx):
        asyncio.create_task(reply(row[0]))
