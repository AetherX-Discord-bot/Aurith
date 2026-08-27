message_sender = None


def set_message_sender(sender):
    global message_sender
    message_sender = sender


def reply(text, alias=1):
    if message_sender:
        try:
            message_sender(text, alias)
        except Exception as e:
            print(f"[REPLY] message sender failed: {e}")
    else:
        print(f"[REPLY] {text}")


def changeroom(pocki):
    return