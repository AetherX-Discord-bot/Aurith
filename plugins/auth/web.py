from flask import Flask, request, jsonify, render_template_string, redirect, make_response, session
import requests
import sqlite3
import os
import hashlib
from dependants.reply import reply
import threading
import logging
import urllib.parse
import time
import asyncio

balls = 7873

# ---------------- Helper functions ----------------
def _normalize_fc(fc):
    if not fc:
        return None
    fc_digits = ''.join(ch for ch in str(fc) if ch.isdigit())
    if len(fc_digits) != 12:
        return fc
    return f"{fc_digits[0:4]}-{fc_digits[4:8]}-{fc_digits[8:12]}"


def _gravatar_url(email):
    email_normalized = (email or "").strip().lower()
    hash_value = hashlib.md5(email_normalized.encode('utf-8')).hexdigest()
    return f"https://www.gravatar.com/avatar/{hash_value}?d=identicon&s=128"


def _get_user_row_by_name(username):
    if not username:
        return None, False
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE AUusername=? OR Discordusername=?', (username, username))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None, False

    is_au = False
    try:
        is_au = bool(row[1] and str(row[1]).strip().lower() == str(username).strip().lower())
    except Exception:
        is_au = False

    return row, is_au


def _profile_dict_from_row(row, include_private=False, include_webpage=False):
    if not row or row['registered'] == 0:
        return None
    elif row['illegalsinmyyard']:
        return 451

    profile = {
        'id': row['id'],
        'display': row['display'],
        'au_username': row['AUusername'],
        'discord_username': row['Discordusername'],
        'bio': row['bio'],
        'friend_code_3ds': _normalize_fc(row['friend_code_3ds']),
        'email': row['email'],
        'owner': bool(row['owner']),
        'banned': bool(row['banned']) or bool(row['aucbanned']) or bool(row['read_only']),
        'gravatar': _gravatar_url(row['email'])
    }

    discord_status_text = ""
    discord_id = row['discord_id']
    if discord_id:
        try:
            res = requests.get(f"{DISCORD_API_URL}/{discord_id}", timeout=3)
            if res.status_code == 404:
                discord_status_text = "Discord: User not found"
            else:
                data = res.json()
                status = data.get("status", "offline")
                activities = data.get("activities", [])
                discord_status_text = f"{status}"
                if activities:
                    discord_activities = "\nActivities: " + ", ".join(activities)
                    print(discord_activities)
        except Exception as e:
            discord_status_text = f"Discord Status; Unable to fetch ({e})"
        profile["discstatus"] = discord_status_text

    if not include_private:
        profile.pop('email', None)

    return profile

# ---------------- Flask app ----------------
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET") or secrets.token_hex(16)

# ---------------- Health and root ----------------
@app.route('/health')
def health():
    return "OK", 200

@app.route('/')
def root():
    return redirect("/health")

# ---------------- Start server ----------------
def start_web3():
    def run_app():
        try:
            import flask.cli
            flask.cli.show_server_banner = lambda *args, **kwargs: None
        except Exception:
            pass
        # logging.getLogger('werkzeug').setLevel(logging.ERROR)
        app.run(host='0.0.0.0', port=DISCORD_LINKING_PORT, debug=False, use_reloader=False)

    t = threading.Thread(target=run_app, daemon=True)
    t.start()
    return t