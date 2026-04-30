from .ai import ai_respond

def start():
    """Start the companion AI plugin"""
    # No background threads needed
    pass

def handle_message(content, ctx):
    """Handle messages for AI responses"""
    return None
    if not content.startswith("/"):
        ai_respond(ctx["username"], content)

def on_shutdown():
    """Shutdown hook"""
    pass