import importlib.util
from pathlib import Path
import asyncio

async def game(user, game_name):
    # top/handlers/gameloader.py -> top/
    top = Path(__file__).resolve().parent.parent

    # Dynamically produce:
    # top/games/<game_name>/game.py
    game_path = top / "games" / game_name / "game.py"

    if not game_path.is_file():
        print(f"Game '{game_name}' does not exist.")
        return

    spec = importlib.util.spec_from_file_location(
        f"games.{game_name}.game",
        game_path
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    await module.run(user)