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
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE AUusername=?', (username,))
    row = cursor.fetchone()
    conn.close()
    return row, bool(row)

def _profile_dict_from_row(row, include_private=False):
    if not row:
        return None
    profile = {
        'id': row[0],
        'au_username': row[1],
        'discord_username': row[2],
        'discord_user_token': row[13],
        'bio': row[3],
        'friend_code_3ds': _normalize_fc(row[4]),
        'display': row[5],
        'badges': row[6],
        'email': row[7],
        'can_assign_badges': bool(row[8]),
        'owner': bool(row[9]),
        'pointless_hexadecimal': row[10],
        'banned': bool(row[11]),
        'read_only': bool(row[12]),
        'gravatar': _gravatar_url(row[7])
    }
    if not include_private:
        profile.pop('email', None)
        profile.pop('pointless_hexadecimal', None)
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