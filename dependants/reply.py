import asyncio
from dependants.wsmanager import get_connection

async def sendmessage(message):
    ws = await get_connection()
    await ws.send(f"msg|{message}|\n")
    return True

async def reply(text, alias=1):
    if "\n" in text:
        text = text.replace("\n", " -- ")
    await sendmessage(text)
    return


def changeroom(pocki):
    return

def set_message_sender():
    return