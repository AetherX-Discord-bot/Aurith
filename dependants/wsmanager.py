import asyncio
import websockets

# Singleton connection holder
_connection = None

async def get_connection(connectionid=0):
    global _connection
    if _connection is None:
        # Create the connection once
        _connection = await websockets.connect("ws://startendo.org:7071")
    return _connection

async def close_connection(connectionid=0):
    global _connection
    if _connection:
        await _connection.close()
        _connection = None
