from dependants.reply import reply
import sqlite3
import asyncio


COMMAND = "profile"
DISPLAY = "profile {username}"
ARGS = True
INFO = "View the profile of another user"

async def run(ctx, full):
    conn = sqlite3.connect('database.db')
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
    if user[15]:
        if user[12] == 1:
            await reply('This user has been banned from Aurith')
            conn.close()
            return
        if user[16] == 1:
            await reply('This user has had their account closed due to a lawful order')
            conn.close()
            return
        profile = None
        if user[6]:
            profile = f"{user[6]}\n{musername}'s profile:"
        if user[3]:
            if profile:
                profile += f"\nBio: {user[3]}"
            else:
                profile = f"{musername}'s profile:\nBio: {user[3]}"
        if user[4]:
            try:
                fc = str(user[4])
                fc_digits = ''.join(ch for ch in fc if ch.isdigit())
                fc_digits = fc_digits.zfill(12)
                fc_display = f"{fc_digits[0:4]}-{fc_digits[4:8]}-{fc_digits[8:12]}"
            except Exception:
                fc_display = str(user[4])
            if profile:
                profile += f"\nFriend Code: {fc_display}"
            else:
                profile = f"{musername}'s profile:\nFriend Code: {fc_display}"
        if musername == "aurorachat":
            if not profile:
                profile = "G O D"
            profile += "\nStatus: Godly being that can delete you in seconds"
        elif user[5]:
            if user[5] > 0 and user[5] < 10:
                if profile:
                    profile += f"\nStatus: Newcomer"
                else:
                    profile = f"{musername}'s profile:\nStatus: Newcomer"
            elif user[5] >= 10 and user[5] < 50:
                if profile:
                    profile += f"\nStatus: New but sent more than 10 messages"
                else:
                    profile = f"{musername}'s profile:\nStatus: New but sent more than 10 messages"
            elif user[5] >= 50 and user[5] < 100:
                if profile:
                    profile += f"\nStatus: Regular"
                else:
                    profile = f"{musername}'s profile:\nStatus: Regular"
            elif user[5] >= 500:
                if profile:
                    profile += f"\nStatus: Veteran"
                else:
                    profile = f"{musername}'s profile:\nStatus: Veteran"
        if profile:
            await reply(f"{profile}\n-# [You can view their profile on the website at https://aurith.net/user/{musername}]")
        else:
            await reply(f"{musername} didnt setup a profile yet... @ them 200 times")
    else:
        await reply("User is not registered.")
    conn.close()