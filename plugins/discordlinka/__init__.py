from .web import start_web2

def start():
    """Start the Discord link plugin"""
    web_thread = start_web2()
    return web_thread  # Return threads for joining later

def on_shutdown():
    """Shutdown hook"""
    pass