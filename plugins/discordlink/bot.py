import discord
from discord.ext import commands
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

# Store status by Discord user ID
user_status = {}


def status_from_member(member: discord.Member):
    status_info = {
        "id": member.id,
        "username": member.name,
        "display_name": member.display_name,
        "status": str(member.status),
        "activities": []
    }

    for activity in member.activities:
        if isinstance(activity, discord.Game):
            status_info["activities"].append(
                f"Playing {activity.name}"
            )

        elif isinstance(activity, discord.Spotify):
            status_info["activities"].append(
                f"Listening to {activity.title} by "
                f"{', '.join(activity.artists)}"
            )

        elif isinstance(activity, discord.Streaming):
            status_info["activities"].append(
                f"Streaming {activity.name}"
            )

        elif isinstance(activity, discord.CustomActivity):
            status_info["activities"].append(
                f"Custom: {activity.name}"
            )

        else:
            status_info["activities"].append(
                str(activity.type)
            )

    return status_info


# -------- Discord Events --------

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}", flush=True)

    # Populate cache with members already available to the bot
    for guild in bot.guilds:
        for member in guild.members:
            user_status[member.id] = status_from_member(member)


@bot.event
async def on_presence_update(before, after):
    user_status[after.id] = status_from_member(after)


@bot.event
async def on_member_update(before, after):
    user_status[after.id] = status_from_member(after)


# -------- Flask API --------

@app.route("/status/<int:user_id>")
def get_status(user_id):
    # Try cached presence first
    info = user_status.get(user_id)

    if info is not None:
        return jsonify(info)

    async def find_member():
        for guild in bot.guilds:
            # First check discord.py's member cache
            member = guild.get_member(user_id)

            if member is not None:
                info = status_from_member(member)
                user_status[user_id] = info
                return info

            # If not cached, try fetching the member by ID
            try:
                member = await guild.fetch_member(user_id)

                if member is not None:
                    info = status_from_member(member)
                    user_status[user_id] = info
                    return info

            except (discord.NotFound, discord.Forbidden):
                continue
            except discord.HTTPException as e:
                print(
                    f"Failed to fetch {user_id} from {guild.id}: {e}",
                    flush=True
                )

        return None

    future = asyncio.run_coroutine_threadsafe(
        find_member(),
        bot.loop
    )

    try:
        info = future.result(timeout=5)
    except Exception as e:
        print(e, flush=True)
        info = None

    if info is None:
        return jsonify({
            "error": "User not found",
            "id": user_id
        }), 404

    return jsonify(info)


# -------- Threaded Flask --------

def start_status_server():
    """Run Flask in a daemon thread so it doesn't block Discord."""

    t = threading.Thread(
        target=lambda: app.run(
            host="0.0.0.0",
            port=5003,
            debug=False,
            use_reloader=False
        ),
        daemon=True
    )

    t.start()
    return t


# -------- Bot runner --------

def stinkyman():
    flask_thread = start_status_server()

    discord_thread = threading.Thread(
        target=lambda: bot.run(TOKEN),
        daemon=True
    )

    discord_thread.start()

    return flask_thread