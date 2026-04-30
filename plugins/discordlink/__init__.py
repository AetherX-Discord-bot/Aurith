from .bot import stinkyman
from .web import start_web2

def start():
    """Start the Discord link plugin"""
    web_thread = start_web2()
    bot_thread = stinkyman()
    return [web_thread, bot_thread]  # Return threads for joining later

def on_shutdown():
    """Shutdown hook"""
    pass