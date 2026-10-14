from dependants.reply import reply
import sqlite3
import asyncio


COMMAND = "profile"
DISPLAY = "profile {username}"
ARGS = True
INFO = "View the profile of another user"

async def run(ctx, full):
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    # /profile expiemaid
    parts = full.split(maxsplit=1)

    if len(parts) > 1:
        musername = parts[1].strip()
    else:
        musername = ctx["username"]   # or ctx.get("username")

    cursor.execute("SELECT * FROM users WHERE AUusername=?", (musername,))
    user = cursor.fetchone()
    if not user:
        await reply("This user does not exist at all!")
        return
    if user['registered']:
        if user['banned'] == 1:
            await reply('This user has been banned from Aurith')
            conn.close()
            return
        if user['illegalsinmyyard'] == 1:
            await reply('This user has had their account closed due to a lawful order')
            conn.close()
            return
        profile = None
        if user['display']:
            profile = f"{user['display']}\n{musername}'s profile:"
        if user['bio']:
            if profile:
                profile += f"\nBio: {user['bio']}"
            else:
                profile = f"{musername}'s profile:\nBio: {user['bio']}"
        if user['friend_code_3ds']:
            try:
                fc = str(user['friend_code_3ds'])
                fc_digits = ''.join(ch for ch in fc if ch.isdigit())
                fc_digits = fc_digits.zfill(12)
                fc_display = f"{fc_digits[0:4]}-{fc_digits[4:8]}-{fc_digits[8:12]}"
            except Exception:
                fc_display = str(user['friend_code_3ds'])
            if profile:
                profile += f"\nFriend Code: {fc_display}"
            else:
                profile = f"{musername}'s profile:\nFriend Code: {fc_display}"
        if musername == "aurorachat":
            if not profile:
                profile = "G O D"
            profile += "\nStatus: Godly being that can delete you in seconds"
        if profile:
            await reply(f"{profile}\n-# [You can view their profile on the website at https://aurith.net/user/{musername}]")
        else:
            await reply(f"{musername} didnt setup a profile yet... @ them 200 times")
    else:
        await reply("User is not registered.")
    conn.close()