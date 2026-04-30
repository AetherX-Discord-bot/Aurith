"""
Example Plugin for Aurora Chatbot

This plugin demonstrates how to create addons for the bot.
It shows basic functionality like responding to messages and logging events.
"""

def start():
    """Called when the bot starts up. Use this to initialize background services."""
    return None  # This is used because this plugin is actually loaded :sob:
    print("[Example Plugin] Starting up...")
    # You could start threads, timers, or other background processes here
    return None  # Return a thread/object if you need to track it for shutdown

def handle_message(content, ctx):
    """
    Called for every chat message (after commands are processed).

    Args:
        content: The message text
        ctx: Context dict with 'username', 'platform', 'receiver' keys
    """
    return None  # Same thing here
    username = ctx.get('username', 'unknown')
    platform = ctx.get('platform', 'unknown')

    # Respond to specific keywords
    if 'hello' in content.lower():
        from dependants.reply import reply
        reply(f"Hello {username}! This is the example plugin responding from {platform}!")

    # Log all messages containing 'test'
    if 'test' in content.lower():
        print(f"[Example Plugin] Test message from {username} on {platform}: {content}")

    # Special handling for DMs
    if ctx.get('receiver') and ctx['receiver'] != ctx.get('username'):
        print(f"[Example Plugin] DM from {username} to {ctx['receiver']}: {content}")

def on_shutdown():
    """Called when the bot is shutting down. Use this for cleanup."""
    print("[Example Plugin] Shutting down...")
    # Clean up any resources, close connections, etc.