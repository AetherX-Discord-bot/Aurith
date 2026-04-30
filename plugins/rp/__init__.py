import threading
from .rp_server import run_rp_server, setup

def start():
    """Start the RP plugin"""
    setup()
    thread = threading.Thread(target=run_rp_server, daemon=True)
    thread.start()
    return thread  # Return the thread so it can be joined on shutdown

def on_shutdown():
    """Shutdown hook"""
    print("RP plugin shutting down")