import importlib.util
from pathlib import Path
from dependants.reply import reply
import asyncio

async def game(user, game_name, ctx):
    # top/handlers/gameloader.py -> top/
    top = Path(__file__).resolve().parent.parent
    if not game_name in ["games", "list", "leaderboard"]:

        # Dynamically produce:
        # top/games/<game_name>/game.py
        game_path = top / "games" / game_name / "game.py"

        if not game_path.is_file():
            await reply(f"Game '{game_name}' does not exist.")
            return

        module = importlib.import_module(
            f"plugins.arcade.games.{game_name}.game"
        )

        await module.game(user, ctx)
    else:
        await reply(f"You entered {game_name} or nothing, this script doesnt really know... i am making the game list later")