from .web import start_web

def start():
    balls = start_web()
    return balls

def on_shutdown():
    pass