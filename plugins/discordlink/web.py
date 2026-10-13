from flask import Flask, request, jsonify, render_template_string, redirect, make_response, session
import requests
import sqlite3
import os
import hashlib
from dependants.reply import reply
import threading
import logging
import urllib.parse
import secrets
import time

CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")
DISCORD_SCOPE = "identify"
DISCORD_LINKING_PORT = 7872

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

@app.route('/linking', methods=['GET', 'POST'])
def linking():
    if request.method == 'GET':
        return render_template_string("""
            <h1>Link AU account to Discord</h1>
            <form method="POST">
                <label>AU Username: <input type="text" name="au_username"></label><br><br>
                <button type="submit">Link</button>
            </form>
        """)

    # POST: redirect to Discord OAuth
    au_username = (request.form.get('au_username') or "").strip()
    if not au_username:
        return "Missing AU username", 400
    elif au_username.lower() == "aurith":
        return "STOP POSING AS AURITH :SOB:", 401

    # store AU username in session for callback
    session['au_username'] = au_username
    state = secrets.token_urlsafe(16)
    session['discord_oauth_state'] = state

    oauth_url = (
        f"https://discord.com/api/oauth2/authorize"
        f"?client_id={CLIENT_ID}"
        f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&response_type=code"
        f"&scope={urllib.parse.quote(DISCORD_SCOPE)}"
        f"&state={state}"
    )

    return redirect(oauth_url)

@app.route('/linking/callback')
def linking_callback():
    code = request.args.get('code')
    state = request.args.get('state')

    if not state == session.get('discord_oauth_state'):
        return render_template_string("<h1>Error</h1><p>State mismatch</p>"), 400
    au_username = session.get('au_username')
    if not au_username:
        return render_template_string("<h1>Error</h1><p>AU username missing in session</p>"), 400

    # fetch user row
    db_row, exists = _get_user_row_by_name(au_username)
    if not exists:
        return render_template_string("<h1>Error</h1><p>AU username does not exist</p>"), 404
    if db_row[2]:
        return render_template_string("<h1>Error</h1><p>AU username already linked to Discord</p>"), 401

    # exchange code for access token
    data = {
      'grant_type': 'authorization_code',
      'code': code,
      'redirect_uri': REDIRECT_URI
    }
    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    try:
        token_res = requests.post('https://discord.com/api/v10/oauth2/token', data=urllib.parse.urlencode(data), headers=headers, auth=(CLIENT_ID, CLIENT_SECRET))
        token_res.raise_for_status()
        access_token = token_res.json().get('access_token')
    except Exception as e:
        print(e)
        return render_template_string(f"<h1>Error</h1><p>Failed to get token</p><pre>{e}</pre>"), 500

    # fetch discord user info
    try:
        user_res = requests.get('https://discord.com/api/users/@me', headers={
            'Authorization': f'Bearer {access_token}'
        }, timeout=5)
        user_res.raise_for_status()
        discord_user = user_res.json()
        discord_username = discord_user['username']
    except Exception as e:
        print(e)
        return render_template_string(f"<h1>Error</h1><p>Failed to fetch Discord user info</p><pre>{e}</pre>"), 500

    # update DB
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET Discordusername=?, user_token=? WHERE AUusername=?",
            (discord_username, access_token, au_username)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(e)
        return render_template_string(f"<h1>Error</h1><p>Failed to update database</p><pre>{e}</pre>"), 500

    reply(f"@{au_username} was linked to @{discord_username}")

    return render_template_string(
        "<h1>Success!</h1>"
        "<p>AU profile {{au_username}} has been linked to Discord user {{discord_username}}</p>",
        au_username=au_username,
        discord_username=discord_username
    ), 200

# ---------------- Health and root ----------------
@app.route('/health')
def health():
    return "OK", 200

@app.route('/')
def root():
    return redirect("/linking")

@app.route("/<string:username>")
def stupidstuff(username):
    return "item goes here", 200

# ---------------- Start server ----------------
def start_web2():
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