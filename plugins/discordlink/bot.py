import discord
from discord.ext import commands, tasks
from flask import Flask, jsonify
import threading
import os
import asyncio

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

intents = discord.Intents.default()
intents.members = True
intents.presences = True

bot = commands.Bot(command_prefix="!", intents=intents)
app = Flask(__name__)

# store user statuses using plain usernames
user_status = {}

# -------- Discord Events --------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}", flush=True)

@bot.event
async def on_presence_update(before, after):
    key = after.name  # username only
    status_info = {
        "status": str(after.status),
        "activities": []
    }
    for activity in after.activities:
        if isinstance(activity, discord.Game):
            status_info["activities"].append(f"Playing {activity.name}")
        elif isinstance(activity, discord.Spotify):
            status_info["activities"].append(
                f"Listening to {activity.title} by {', '.join(a for a in activity.artists)}"
            )
        elif isinstance(activity, discord.Streaming):
            status_info["activities"].append(f"Streaming {activity.name}")
        elif isinstance(activity, discord.CustomActivity):
            status_info["activities"].append(f"Custom: {activity.name}")
        else:
            status_info["activities"].append(str(activity.type))
    user_status[key] = status_info

@bot.event
async def on_member_update(before, after):
    key = after.name
    user_status[key] = {"status": str(after.status), "activities": []}

# -------- Flask API --------
@app.route("/status/<username>")
def get_status(username):
    info = user_status.get(username)
    if info is not None:
        return jsonify(info)

    # schedule async fetch on bot's loop without blocking
    async def fetch_member():
        for guild in bot.guilds:
            try:
                async for member in guild.fetch_members(limit=None):
                    if member.name == username:
                        user_status[username] = {"status": str(member.status), "activities": []}
                        return user_status[username]
            except Exception:
                continue
        return None

    future = asyncio.run_coroutine_threadsafe(fetch_member(), bot.loop)
    try:
        info = future.result(timeout=5)  # wait max 5s
    except Exception as e:
        print(e)
        info = None

    if info is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(info)

# -------- Threaded Flask --------
def start_status_server():
    """Run Flask in a daemon thread so it doesn't block Discord"""
    t = threading.Thread(
        target=lambda: app.run(host="0.0.0.0", port=5003, debug=False, use_reloader=False),
        daemon=True
    )
    t.start()
    return t

# -------- Bot runner --------
def stinkyman():
    flask_thread = start_status_server()
    discord_thread = threading.Thread(target=lambda: bot.run(TOKEN), daemon=True)
    discord_thread.start()
    return flask_thread