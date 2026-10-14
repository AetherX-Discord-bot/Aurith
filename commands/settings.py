from dependants.reply import reply
import sqlite3
import asyncio
import json

COMMAND = "set"
INFO = "Set a setting"
DISPLAY = "set {bio/display/fc} {value}"
ARGS = True

def add_item(list_name, item, cursor, conn):
    cursor.execute("SELECT items FROM lists WHERE name=?", (list_name,))
    row = cursor.fetchone()
    if row:
        items = json.loads(row[0])
        if item not in items:
            items.append(item)
        cursor.execute("UPDATE lists SET items=? WHERE name=?",
                       (json.dumps(items), list_name))
        conn.commit()

# Function to remove item
def remove_item(list_name, item, cursor, conn):
    cursor.execute("SELECT items FROM lists WHERE name=?", (list_name,))
    row = cursor.fetchone()
    if row:
        items = json.loads(row[0])
        if item in items:
            items.remove(item)
        cursor.execute("UPDATE lists SET items=? WHERE name=?",
                       (json.dumps(items), list_name))
        conn.commit()


async def run(ctx, full):
    username = ctx.get("username")
    ihatepeople = True
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if full.lower().strip().startswith("set bio "):
        bio = full[8:].strip()
        if ihatepeople:
            exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
            if exists and exists['registered']:
                if exists['read_only'] == 1 or exists['banned'] == 1:
                    await reply("You are in read only mode or banned")
                    return
                cursor.execute("UPDATE users SET bio=? WHERE AUusername=?", (bio, username))
                conn.commit()
                await reply("Bio updated!")
            else:
                await reply("You must register first!")
        else:
            exists = cursor.execute("SELECT * FROM users WHERE Discordusername=?", (username,)).fetchone()
            if exists and exists['registered']:
                if exists['read_only'] == 1 or exists['banned'] == 1:
                    await reply("You are in read only mode or banned")
                    return
                cursor.execute("UPDATE users SET bio=? WHERE Discordusername=?", (bio, username))
                conn.commit()
                await reply("Bio updated!")
            else:
                await reply("You must register first!")
    elif full.lower().strip().startswith("set fc "):
        fc_raw = full[7:].strip()
        fc_digits = ''.join(ch for ch in fc_raw if ch.isdigit())
        if len(fc_digits) != 12:
            await reply("Friend code must contain exactly 12 digits (format ####-####-####). Please try again.")
        else:
            if ihatepeople:
                exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
                if exists and exists['registered']:
                    if exists['read_only'] == 1 or exists['banned'] == 1:
                        await reply("You are in read only mode or banned")
                        return
                    try:
                        cursor.execute("UPDATE users SET friend_code_3ds=? WHERE AUusername=?", (fc_digits, username))
                        conn.commit()
                        await reply("Friend code updated!")
                    except Exception as e:
                        await reply(f"Error updating friend code: {e}")
                else:
                    await reply("You must register first!")
            else:
                exists = cursor.execute("SELECT * FROM users WHERE Discordusername=?", (username,)).fetchone()
                if exists and exists['registered']:
                    if exists['read_only'] == 1 or exists['banned'] == 1:
                        await reply("You are in read only mode or banned")
                        return
                    try:
                        cursor.execute("UPDATE users SET friend_code_3ds=? WHERE Discordusername=?", (fc_digits, username))
                        conn.commit()
                        await reply("Friend code updated!")
                    except Exception as e:
                        await reply(f"Error updating friend code: {e}")
                else:
                    await reply("You must register first!")
    elif full.lower().strip().startswith("set display "):
        new_name = full[12:].strip()
        if ihatepeople:
            exists = cursor.execute("SELECT * FROM users WHERE AUusername=?", (username,)).fetchone()
            if exists and exists['registered']:
                if exists['read_only'] == 1 or exists['banned'] == 1:
                    await reply("You are in read only mode or banned")
                    return
                try:
                    cursor.execute("UPDATE users SET display=? WHERE AUusername=?", (new_name, username))
                    conn.commit()
                    await reply(f"Display name updated to {new_name}!")
                    username = new_name
                except Exception as e:
                    await reply(f"Error updating display name: {e}")
            else:
                await reply("You must register first!")
        else:
            exists = cursor.execute("SELECT * FROM users WHERE Discordusername=?", (username,)).fetchone()
            if exists and exists['registered']:
                if exists['read_only'] == 1 or exists['banned'] == 1:
                    await reply("You are in read only mode or banned")
                    return
                try:
                    cursor.execute("UPDATE users SET display=? WHERE Discordusername=?", (new_name, username))
                    conn.commit()
                    await reply(f"Display name updated to {new_name}!")
                except Exception as e:
                    await reply(f"Error updating display name: {e}")
            else:
                await reply("You must register first!")
    elif full.lower().strip().startswith("set trust "):
        await reply("This command portion is a work in progress")