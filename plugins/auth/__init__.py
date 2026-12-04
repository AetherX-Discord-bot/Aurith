from .web import start_web3

def start():
    """Called when the bot starts up. Use this to initialize background services."""
    web_thread = start_web3()
    return web_thread

def on_shutdown():
    """Called when the bot is shutting down. Use this for cleanup."""
    print("[Example Plugin] Shutting down...")
    # Clean up any resources, close connections, etc.