from dependants.reply import reply
import sqlite3
import os
from plugins.manager import get_plugin_manager
import asyncio

COMMAND = "at plugins"
HIDDEN = True
INFO = "Shows plugin information (owner only)."

plugin_manager = get_plugin_manager()

def _get_user_row_by_name(username):
    """Get user row from database by username"""
    if not username:
        return None, False
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE AUusername=? OR Discordusername=?', (username, username))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None, False

    is_au = False
    try:
        is_au = bool(row[1] and str(row[1]).strip().lower() == str(username).strip().lower())
    except Exception:
        is_au = False

    return row, is_au

def _is_user_owner(username):
    """Check if user is an owner"""
    row, _ = _get_user_row_by_name(username)
    if not row:
        return False
    return bool(row[10])  # owner field

async def run(ctx):
    try:
        # Check if user is owner
        username = ctx.get('username', '')
        if not _is_user_owner(username):
            await reply("You don't have permission to view plugin information.")
            return

        # Get list of plugins
        plugins_dir = os.path.join(os.getcwd(), 'plugins')
        if not os.path.exists(plugins_dir):
            await reply("No plugins directory found.")
            return

        plugin_names = []
        for item in os.listdir(plugins_dir):
            plugin_path = os.path.join(plugins_dir, item)
            if os.path.isdir(plugin_path) and not item.startswith('__'):
                plugin_names.append(item)

        if not plugin_names:
            await reply("No plugins found.")
            return

        # Display plugin information
        await reply(f"Found {len(plugin_names)} plugins:")
        for plugin_name in sorted(plugin_names):
            enabled_status = "Enabled" if plugin_manager.is_plugin_enabled(plugin_name) else "Disabled"
            await reply(f"\n--- {plugin_name.upper()} ({enabled_status}) ---")

            # Try to read INFO file
            info_file = os.path.join(plugins_dir, plugin_name, 'INFO')
            if os.path.exists(info_file):
                try:
                    with open(info_file, 'r') as f:
                        info_content = f.read().strip()
                        if info_content:
                            await reply(f"INFO: {info_content}")
                        else:
                            await reply("INFO: (empty)")
                except Exception as e:
                    await reply(f"INFO: Error reading file - {e}")
            else:
                await reply("INFO: No info file")

            # Try to read DEVS file
            devs_file = os.path.join(plugins_dir, plugin_name, 'DEVS')
            if os.path.exists(devs_file):
                try:
                    with open(devs_file, 'r') as f:
                        devs_content = f.read().strip()
                        if devs_content:
                            await reply(f"DEVS: {devs_content}")
                        else:
                            await reply("DEVS: (empty)")
                except Exception as e:
                    await reply(f"DEVS: Error reading file - {e}")
            else:
                await reply("DEVS: No devs file")

    except Exception as e:
        print(f"An error occurred while running the plugins command: {e}")
        await reply("An error occurred while retrieving plugin information. Please try again later.")