import asyncio
import websockets

_servers = {
    "test-official": {
        "uri": "ws://localhost:7077",
    },
    "official": {
        "uri": "ws://144.217.26.87:7071",
    },
    "aurith proxy": {
        "uri": "wss://auc.aurith.net",
    },
}

_connections = {}


async def get_connection(connectionid="official"):
    if connectionid not in _connections:
        print(f"connectionid {connectionid} is not in the _servers config in wsmanager.py, it will default to \"official\" to continue working...")
        connectionid="official"
    if connectionid in _connections:
        return _connections[connectionid]

    config = _servers[connectionid]

    connection = await websockets.connect(config["uri"])
    _connections[connectionid] = connection

    return connection

async def close_connection(connectionid=0):
    print("later, will it work")
