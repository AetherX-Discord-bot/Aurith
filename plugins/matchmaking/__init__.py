from asyncio import create_task
from .handlers.chatmessagehandler import handlechat
from .handlers.thethreadthing import threadthing

def start():
    return create_task(threadthing())

def handle_message(content, ctx):
    if content.startswith("/matchmake") or content.startswith("/matchmaking"):
        create_task(handlechat(content, ctx))
    return