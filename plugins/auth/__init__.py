"""
Aurora Auth Plugin

This plugin starts an auth web endpoint and accepts `.aauth <code>` commands.
"""
import threading
from dependants.reply import reply
from .auth import oauth, webserver

COMMAND = None

def start():
    """Start the auth web endpoint in a background thread."""
    auth_thread = threading.Thread(target=webserver, daemon=True)
    auth_thread.start()
    return auth_thread

def handle_message(content, ctx):
    """
    Called for every chat message (after commands are processed).

    Args:
        content: The message text
        ctx: Context dict with 'username', 'platform', 'receiver' keys
    """
    if not content.strip().lower().startswith(".aauth"):
        return

    auth_code = content.strip()[6:].strip()
    if not auth_code:
        reply("[Auth Plugin] No code provided. Use .aauth <code>")
        return

    oauth(auth_code, ctx)

def on_shutdown():
    """Called when the bot is shutting down."""
    print("[Auth Plugin] Shutting down...")
