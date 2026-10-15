from .bot import stinkyman

def start():
    """Start the Discord link plugin"""
    bot_thread = stinkyman()
    return bot_thread  # Return threads for joining later

def on_shutdown():
    """Shutdown hook"""
    pass