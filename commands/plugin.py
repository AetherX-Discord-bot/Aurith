from dependants.reply import reply
import sqlite3
import os
from plugins.manager import get_plugin_manager
import asyncio

COMMAND = "plugin"
ARGS = True
HIDDEN = True
INFO = "Enable/disable plugins or show plugin status (owner only)."

plugin_manager = get_plugin_manager()


def _get_user_row_by_name(username):
    try:
        if not username:
            return None, False

        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE AUusername=?', (username,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None, False

        is_au = False
        try:
            is_au = bool(row['AUusername'] and str(row['AUusername']).strip().lower() == str(username).strip().lower())
        except Exception as e:
            is_au = False

        return row, is_au
    except Exception as e:
        print(e)
        return None, False


def _is_user_owner(username):
    row, _ = _get_user_row_by_name(username)
    if not row:
        return False
    return bool(row['owner'])


def _find_plugin_name(plugin_name):
    if not plugin_name:
        return None

    normalized = plugin_name.strip().lower()
    for candidate in plugin_manager.get_available_plugins():
        if candidate.lower() == normalized:
            return candidate
    return None


async def run(ctx, full):
    try:
        username = ctx.get('username')
        if not _is_user_owner(username):
            return

        raw_args = full[len(COMMAND):].strip() if full.startswith(COMMAND) else full.strip()
        parts = raw_args.split()
        if not parts:
            await reply("Usage: /plugin <list-status-enable-disable> [plugin_name]")
            return

        action = parts[0].lower()
        plugin_name = " ".join(parts[1:]).strip()

        if action == "list":
            available = plugin_manager.get_available_plugins()
            if not available:
                await reply("No plugins found.")
                return
            pluginlist = "Available plugins:"
            for plugin in sorted(available):
                pluginlist += f"\n- {plugin} ({'Enabled' if plugin_manager.is_plugin_enabled(plugin) else 'Disabled'})"
            await reply(pluginlist)
            return

        if action == "status":
            if not plugin_name:
                await reply("Usage: at plugin status <plugin_name>")
                return
            requested = plugin_name
            plugin_name = _find_plugin_name(plugin_name)
            if not plugin_name:
                await reply(f"Plugin not found: {requested}")
                return
            state = "enabled" if plugin_manager.is_plugin_enabled(plugin_name) else "disabled"
            await reply(f"Plugin {plugin_name} is currently {state}.")
            return

        if action in ("enable", "disable"):
            if not plugin_name:
                await reply(f"Usage: at plugin {action} <plugin_name>")
                return
            plugin_name = _find_plugin_name(plugin_name)
            if not plugin_name:
                await reply(f"Plugin not found: {plugin_name}")
                return

            if action == "enable":
                if plugin_manager.is_plugin_enabled(plugin_name):
                    await reply(f"Plugin {plugin_name} is already enabled.")
                    return
                plugin_manager.enable_plugin(plugin_name)
                loaded = plugin_manager.get_plugin_module(plugin_name)
                if not loaded:
                    if plugin_manager.start_plugin(plugin_name):
                        await reply(f"Plugin {plugin_name} enabled and started.")
                    else:
                        await reply(f"Plugin {plugin_name} enabled. It will be loaded on next restart.")
                else:
                    await reply(f"Plugin {plugin_name} enabled.")
                return

            if action == "disable":
                if not plugin_manager.is_plugin_enabled(plugin_name):
                    await reply(f"Plugin {plugin_name} is already disabled.")
                    return
                plugin_manager.disable_plugin(plugin_name)
                if plugin_manager.unload_plugin(plugin_name):
                    await reply(f"Plugin {plugin_name} disabled and unloaded.")
                else:
                    await reply(f"Plugin {plugin_name} disabled.")
                return

        await reply("Unknown action. Usage: at plugin <list-status-enable-disable> [plugin_name]")
    except Exception as e:
        print(f"An error occurred while running the plugin management command: {e}")
        await reply("An error occurred while handling plugin management. Please try again later.")