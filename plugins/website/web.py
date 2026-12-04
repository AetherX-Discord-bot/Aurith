from concurrent.futures.thread import _threads_queues
import os
import time
import threading
import logging
import asyncio
from logging import critical, info, warning, error
import sqlite3
import hashlib
from dotenv import load_dotenv
from dependants.reply import reply
import requests
import json
import flask

conn = None
cursor = None
BOT_API_PORT = 7871
_api_rate_limit_states = {}
DISCORD_API_URL="https://localhost:7872"
# VERIFICATION_TOKENS = ["fbf2bf04-47c4-4d89-8a4c-a2d9eb1d6fa4|notbeingusedafterthissection|399999920374052784235782304870129385612487937830925743975799943256984371028473089746655"]

PFP_BASE_URL = "https://expiemaid.net/IMAGES/hidden/outsideitems/mirage/" # These are drawings from a friend, they made these drawings as default profile pictures for Chatterbox, I have their permission to use them

PFP_OPTIONS = [
    "envelope.jpeg",
    "garland.jpeg",
    "lucky.jpeg",
    "plane.jpeg",
    "ribbon.jpeg",
    "tag.jpeg"
]

def _pfp_url(user_id):
    index = int(
        hashlib.sha256(str(user_id).encode()).hexdigest(),
        16
    ) % len(PFP_OPTIONS)

    return PFP_BASE_URL + PFP_OPTIONS[index]

def _setup_database():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS tokens (
                    TOKEN TEXT PRIMARY KEY UNIQUE,
                    developer TEXT UNIQUE,
                    bypass_rate_limit INTEGER DEFAULT 0,
                    write INTEGER DEFAULT 0,
                    read_email INTEGER DEFAULT 0,
                    last_used INTEGER DEFAULT 0
                  )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    AUusername TEXT UNIQUE,
                    Discordusername TEXT UNIQUE,
                    bio TEXT,
                    friend_code_3ds INTEGER,
                    display TEXT,
                    badges TEXT DEFAULT '',
                    email TEXT,
                    can_assign_badges INTEGER DEFAULT 0,
                    owner BOOLEAN DEFAULT 0,
                    pointless_hexadecimal TEXT UNIQUE,
                    banned BOOLEAN DEFAULT 0,
                    read_only BOOLEAN DEFAULT 0,
                    dis_id INTEGER UNIQUE,
                    registered BOOLEAN DEFAULT 0,
                    illegalsinmyyard BOOLEAN DEFAULT 0
                   )''')
    conn.close()
    return

#def _check_token(req):
#    token = (
#        req.headers.get("Authorization")
#        or req.args.get("token")
#    )
#
#    body_json = req.get_json(silent=True) or {}
#    token = token or body_json.get("token")
#
#    form_data = req.form.get("data")
#    if form_data:
#        try:
#            inner = json.loads(form_data)
#            token = token or inner.get("verification_token") or inner.get("token")
#        except:
#            pass
#
#    return token in VERIFICATION_TOKENS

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
        'discord_id': row['discord_id'],
        'bio': row['bio'],
        'friend_code_3ds': _normalize_fc(row['friend_code_3ds']),
        'email': row['email'],
        'owner': bool(row['owner']),
        'banned': bool(row['banned']) or bool(row['aucbanned']) or bool(row['read_only']),
        'gravatar': _gravatar_url(row['email']) if row['email'] else _pfp_url(row['id'])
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
                    info(discord_activities)
        except Exception as e:
            discord_status_text = f"Discord Status; Unable to fetch ({e})"
        profile["discstatus"] = discord_status_text

    if not include_private:
        profile.pop('email', None)

    return profile

# "balls itchy"

def start_web():
    app = flask.Flask(__name__, template_folder="HTML/TEMPLATES")

    @app.route('/credits')
    def credits():
        return flask.send_from_directory("HTML", "credits.html")

    @app.route('/health')
    def health():
        return "OK", 200

    @app.route('/api')
    @app.route('/api/')
    @app.route('/api/user')
    @app.route('/api/user/')
    @app.route('/api/pokestaff')
    @app.route('/api/pokestaff/')
    def theydida400():
        return flask.jsonify({"error": "No longer a thing"}), 410

    @app.route('/css/<path:filename>')
    def serve_css(filename):
        return flask.send_from_directory("HTML/styling", filename)

    @app.route('/', methods=['GET', 'POST'])
    def index():
        if flask.request.method == 'POST':
            username = flask.request.form.get('username', '').strip()
            platform = flask.request.form.get('platform', '').strip()
            resp = flask.make_response(flask.redirect('/profile'))
            if username:
                resp.set_cookie('au_user', username, max_age=60*60*24*30)
            if platform:
                resp.set_cookie('au_platform', platform, max_age=60*60*24*30)
            return resp

        #return flask.send_from_directory("HTML", "thanks.html")

        return flask.send_from_directory("HTML", "root.html")

    @app.route('/rules')
    def rules():
        return flask.send_from_directory("HTML", "rules.html")

    @app.route('/faq')
    def faq():
        return flask.send_from_directory("HTML", "faq.html")

    @app.route('/oldinfo')
    def oldinfo():
        return flask.send_from_directory("HTML", "oldinfo.html")

    @app.route('/info')
    def info():
        return flask.send_from_directory("HTML", "info.html")

    @app.route('/commands')
    def commands():
        return flask.send_from_directory("HTML", "commands.html")

    @app.route('/license')
    def license():
        return flask.send_file("FILES/license", mimetype="text/plain", as_attachment=False)

    @app.route('/profile')
    def profile():
        username = flask.request.cookies.get('au_user')
        if not username:
            return flask.redirect('/')
        row, is_au = _get_user_row_by_name(username)
        d = _profile_dict_from_row(row, False, True)
        if d == 451:
            return flask.abort(451)
        elif not d:
            return flask.render_template("no_profile.html", u=username), 404
        else:
            return flask.render_template("profile.html", p=d)

    @app.route('/user/<string:username>')
    def public_user(username):
        row, _ = _get_user_row_by_name(username)
        d = _profile_dict_from_row(row, False, True)
        if d == 451 or d == 410:
            return flask.abort(451)
        elif not d:
            return flask.render_template("no_profile.html", u=username), 404
        else:
            return flask.render_template("profile.html", p=d)

    # I dont even understand what REST API I just made... Or any of the code :sob:
    @app.route('/api/user/<string:username>', methods=['GET', 'POST'])
    def api_user(username):
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        # FINALLY ADDED IT! Someone decided to scrape my bot's database apparently...
        token = flask.request.args.get("token") or flask.request.headers.get("Authorization")
        if not token:
            token = flask.request.headers.get("Authorization")

        if not token:
            return flask.jsonify({"error": "missing token"}), 401

        cursor.execute("SELECT * FROM tokens WHERE TOKEN=?", (token,))
        token_row = cursor.fetchone()

        forwarded_for = flask.request.headers.get("X-Forwarded-For", "")
        client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else flask.request.remote_addr
        if not client_ip:
            client_ip = "unknown"

        if username == "tokeninfo":
            return flask.jsonify(
                        token=token_row[0],
                        developer=token_row[1],
                        bypass_rate_limit=token_row[2],
                        write=token_row[3],
                        read_email=token_row[4],
                        last_used=token_row[5],
                        client_ip=client_ip
                    )

        #I dont even understand what I just made here... but it's a type thing for whether to search by discord or aurorachat usernames
        type_value = flask.request.args.get("Type")

        if type_value is None:
            type_value = flask.request.headers.get("Type")

        if type_value is not None:
            try:
                type_value = int(type_value)
            except ValueError:
                return flask.jsonify({
                    "error": "Please provide either 0 or 1 in your Type value",
                    "extra": "You have added a character that isnt a number :sob:"
                }), 400
            if type_value not in (0, 1):
                return flask.jsonify({
                    "error": "Please provide either 0 or 1 in your Type value",
                    "typereturned": type_value
                }), 400
        else:
            type_value = 1

        # rate limit: if a valid token is provided, token+IP gets 2s rate limiting.
        # if no valid token is provided, fallback to IP-only limiting at 30s.
        now = time.time()
        if token:
            if token_row:
                bypass_rate_limit = bool(token_row[2])
                rate_limit_key = f"token:{token}:{client_ip}"
                last_used = _api_rate_limit_states.get(rate_limit_key, 0)

                if not bypass_rate_limit and now - last_used < 2:
                    retry_after = int(2 - (now - last_used))
                    return flask.jsonify({"error": "rate limit exceeded", "retry_after_seconds": retry_after}), 429

                _api_rate_limit_states[rate_limit_key] = now
                cursor.execute("UPDATE tokens SET last_used=? WHERE TOKEN=?", (int(now), token))
                conn.commit()
                info(f"API request for user {username} with token {token_row[0]} (developer: {token_row[1]}), client_ip={client_ip}") # type: ignore
            else:
                # invalid token still counts under IP fallback limit to prevent abuse.
                rate_limit_key = f"ip:{client_ip}"
                last_used = _api_rate_limit_states.get(rate_limit_key, 0)
                if now - last_used < 30:
                    retry_after = int(30 - (now - last_used))
                    return flask.jsonify({"error": "rate limit exceeded", "retry_after_seconds": retry_after}), 429
                _api_rate_limit_states[rate_limit_key] = now
                return flask.jsonify({"error": "invalid token"}), 403
        else:
            rate_limit_key = f"ip:{client_ip}"
            last_used = _api_rate_limit_states.get(rate_limit_key, 0)
            if now - last_used < 30:
                retry_after = int(30 - (now - last_used))
                return flask.jsonify({"error": "missing token", "retry_after_seconds": retry_after}), 429
            _api_rate_limit_states[rate_limit_key] = now
            return flask.jsonify({"error": "missing token"}), 401

        row, _ = _get_user_row_by_name(username)
        d = _profile_dict_from_row(row, bool(token_row[4]))

        if d == 451 or d == 410:
            return flask.jsonify({"error": "Profile not able to be accessed", "ERRORCODE": d}), 451
        elif not d:
            return flask.jsonify({"error": "Profile not found"}), 404
        else:

            if flask.request.method == 'POST':
                # require write access for updates
                if not token_row:
                    warning(f"Denied update attempt for user {username} with invalid token from client {client_ip}")
                    return flask.jsonify({"error": "invalid token"}), 403

                if not bool(token_row[3]):
                    warning(f"Denied update attempt for user {username} with token {token_row[0]} (developer: {token_row[1]}) from client {client_ip} due to insufficient permissions")
                    return flask.jsonify({"error": "write permission required"}), 403

                data = flask.request.get_json(silent=True)
                if not isinstance(data, dict):
                    return flask.jsonify({"error": "invalid json payload"}), 400

                allowed = {
                    'AUusername': 'AUusername',
                    'bio': 'bio',
                    'friend_code_3ds': 'friend_code_3ds',
                    'display': 'display',
                    'badges': 'badges',
                    'email': 'email'
                }

                update_fields = {}
                for key, value in data.items():
                    if key not in allowed:
                        continue
                    if key == 'friend_code_3ds' and value is not None:
                        fc_digits = ''.join(ch for ch in str(value) if ch.isdigit())
                        if len(fc_digits) != 12:
                            return flask.jsonify({"error": "friend_code_3ds must contain exactly 12 digits"}), 400
                        update_fields[allowed[key]] = fc_digits
                    elif key in ('can_assign_badges', 'owner') and value is not None:
                        try:
                            update_fields[allowed[key]] = 1 if int(value) else 0
                        except Exception:
                            return flask.jsonify({"error": f"{key} must be 0 or 1"}), 400
                    elif value is not None:
                        update_fields[allowed[key]] = str(value)

                if not update_fields:
                    return flask.jsonify({"error": "no updatable fields provided"}), 400

                set_clause = ', '.join(f"{col}=?" for col in update_fields.keys())
                values = list(update_fields.values())
                cursor.execute(f"UPDATE users SET {set_clause} WHERE AUusername=? OR Discordusername=?", values + [username, username])
                conn.commit()

                row, _ = _get_user_row_by_name(username)
                updated = _profile_dict_from_row(row, bool(token_row[4]))
                warning(f"Updated user {username} via API token {token_row[0]} (developer: {token_row[1]}) from client {client_ip}, fields updated: {list(update_fields.keys())}") # Temporary logging for external developer updates
                return flask.jsonify({"success": True, "user": updated})

            return flask.jsonify(d)

    @app.route('/DOCS/EXTDEVELOPMENT')
    def externaldevelopment():
        return flask.render_template('DEVDOCS1.html')

    @app.route('/status')
    def status():
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        try:
            # newest entry per section
            cursor.execute("""
                SELECT SECTION, HTTP_CODE, timestamp
                FROM heartbeats
                WHERE timestamp IN (
                    SELECT MAX(timestamp)
                    FROM heartbeats
                    GROUP BY SECTION
                )
                ORDER BY SECTION ASC
            """)
            latest = cursor.fetchall()

            # history (limit 50)
            cursor.execute("""
                SELECT SECTION, HTTP_CODE, timestamp
                FROM heartbeats
                ORDER BY timestamp DESC
                LIMIT 50
            """)
            history = cursor.fetchall()

            # build HTML
            html = "<h1>Aurith Status</h1>"
            html += "<h2>Current Status Per Category</h2><ul>"

            for section, code, ts in latest:
                ts_fmt = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))
                html += f"<li><b>{section}</b>: HTTP {code} at {ts_fmt}</li>"

            html += "</ul>"
            html += "<p><i>Website clearly works *wink*</i></p>"

            html += "<h2>Recent History</h2><ul>"
            for section, code, ts in history:
                ts_fmt = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))
                html += f"<li>{ts_fmt} — {section} — HTTP {code}</li>"
            html += "</ul>"

            return html

        except Exception as e:
            return f"<h1>Error</h1><p>{e}</p>"

    @app.route('/api/internal/databaseusers')
    def internal_databaseusers():
        # This is an internal endpoint for personal reasons, it returns the entire users table in JSON format
        forwarded_for = flask.request.headers.get("X-Forwarded-For", "")
        client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else flask.request.remote_addr
        secret_token = os.getenv("personal_token")
        token = flask.request.args.get("token")
        if token != secret_token:
            critical(f"{client_ip} failed to get the userbase with {token}")
            return flask.jsonify({"error": "invalid token"}), 403

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users")
        rows = cursor.fetchall()
        conn.close()

        users = []
        for row in rows:
            users.append({
                'au_username': row[1],
                'messages_sent': row[5],
                'pointless_hexadecimal': row[12],
            })
        
        critical(f'{client_ip} has gotten {{"users": users}}')
        return flask.jsonify({"users": users})

    @app.route('/api/internal/databasepokestaff')
    def internal_databasepokestaff():
        # This is an internal endpoint for personal reasons, it returns the entire pokemen table in JSON format and is not documented anywhere, if you found this... congrats? but please dont abuse it...
        forwarded_for = flask.request.headers.get("X-Forwarded-For", "")
        client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else flask.request.remote_addr
        token = flask.request.args.get("token")

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT staff, rarity, description FROM pokemen")
        rows = cursor.fetchall()
        conn.close()

        pokestaff = []
        for row in rows:
            pokestaff.append({
                'staff': row[0],
                'rarity': row[1],
                'description': row[2]
            })
        
        critical(f"{client_ip} has accessed internal pokestaff database")
        return flask.jsonify({"pokestaff": pokestaff})

    @app.route('/api/internal/data/usage', methods=['POST'])
    def internal_data_usage():
        # This is an internal endpoint for personal reasons, it allows posting usage data for different bots
        forwarded_for = flask.request.headers.get("X-Forwarded-For", "")
        client_ip = forwarded_for.split(",")[0].strip() if forwarded_for else flask.request.remote_addr
        secret_token = os.getenv("personal_token")
        token = flask.request.args.get("token")
        if token != secret_token:
            return flask.jsonify({"error": "invalid token"}), 403

        data = flask.request.get_json()
        bot_name = data.get("bot_name")
        increment = data.get("increment", 1)  # Default to 1 if not specified

        if not bot_name:
            return flask.jsonify({"error": "missing required field: bot_name"}), 400

        try:
            increment = int(increment)
        except (ValueError, TypeError):
            return flask.jsonify({"error": "increment must be an integer"}), 400

        increment = 1 # Override for now

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        # Ensure table exists
        cursor.execute('''CREATE TABLE IF NOT EXISTS usage (
                            bot_name TEXT PRIMARY KEY,
                            usage_count INTEGER DEFAULT 0
                        )''')

        # Insert with 0 if new, then increment
        cursor.execute("INSERT OR IGNORE INTO usage (bot_name, usage_count) VALUES (?, ?)", (bot_name, 0))
        cursor.execute("UPDATE usage SET usage_count = usage_count + ? WHERE bot_name = ?", (increment, bot_name))

        cursor.execute("SELECT usage_count FROM usage WHERE bot_name = ?", (bot_name,))
        new_count = cursor.fetchone()[0]

        conn.commit()
        conn.close()

        return flask.jsonify({"message": "Usage data incremented successfully", "bot_name": bot_name, "new_usage_count": new_count})
    
    #@app.route('/api/webhook/chat', methods=['POST'])
    #def webhook_chat():
    #    if not _check_token(flask.request):
    #        return flask.jsonify({"error": "invalid token"}), 403
#
    #    data = flask.request.get_json(silent=True) or {}
    #    message = data.get("message")
    #    asyncio.create_task(reply(message))
#
    #    if not message:
    #        return flask.jsonify({"error": "missing message"}), 400
#
    #    asyncio.create_task(reply(message))
    #    return flask.jsonify({"ok": True})
#
#
    #@app.route('/api/webhook/console', methods=['POST'])
    #def webhook_console():
    #    if not _check_token(flask.request):
    #        return flask.jsonify({"error": "invalid token"}), 403
#
    #    data = flask.request.get_json(silent=True) or {}
    #    critical(data)
    #    message = data.get("message")
    #    critical(message)
#
    #    if not message:
    #        return flask.jsonify({"error": "missing message"}), 400
#
    #    asyncio.create_task(reply(message))
    #    return flask.jsonify({"ok": True})
#
    #@app.route('/api/webhooks/kofi', methods=['POST'])
    #def webhook_kofi():
    #    raw = flask.request.form.get("data")
    #    if not raw:
    #        critical("NO DATA")
    #        return flask.jsonify({"error": "missing data"}), 400
#
    #    try:
    #        payload = json.loads(raw)
    #    except:
    #        critical("INVALID JSON")
    #        return flask.jsonify({"error": "invalid json"}), 400
#
    #    if payload.get("type") != "Donation":
    #        critical("NOT DONATION")
    #        return flask.jsonify({"ok": True, "ignored": True}), 200
#
    #    name = payload.get("from_name", "Someone")
    #    if not payload.get("is_public"):
    #        name = "Anonymous"
    #    amount = payload.get("amount", "0.00")
    #    currency = payload.get("currency", "")
#
    #    message = f"{name} has donated {amount} {currency}".strip()
    #    if not payload.get("is_public"):
    #        critical(f"{payload.get('is_public')} has donated {amount} {currency} (hidden)".strip())
    #    else:
    #        critical(message)
#
    #    asyncio.create_task(reply(message))
#
    #    return flask.jsonify({"ok": True})

    @app.errorhandler(403)
    def err403(error):
        return flask.send_from_directory("HTML/errors", "403.html"), 403
    
    @app.errorhandler(404)
    def err404(error):
        return flask.send_from_directory("HTML/errors", "404.html"), 404

    @app.errorhandler(501)
    def err501(error):
        return flask.send_from_directory("HTML/errors", "501.html"), 501

    @app.errorhandler(410)
    def err410(error):
        return flask.send_from_directory("HTML/errors", "410.html"), 410

    @app.errorhandler(451)
    def err451(error):
        return flask.send_from_directory("HTML/errors/hidden", "451.html"), 451

    # run in a thread so the main bot loop can continue
    def run_app():
        # Suppress the Flask/werkzeug production warning/banner in a non-dev deployment
        try:
            import flask.cli
            flask.cli.show_server_banner = lambda *args, **kwargs: None
        except Exception:
            pass
        logging.getLogger('werkzeug').setLevel(logging.ERROR)
        #logging.warning(f"ROOT PATH: {app.root_path}")
        #logging.warning(
        #    f"TEMPLATE PATH: {os.path.abspath(os.path.join(app.root_path, 'HTML/TEMPLATES'))}"
        #)
        app.run(host='0.0.0.0', port=BOT_API_PORT, debug=False, use_reloader=False)

    
    t = threading.Thread(target=run_app, daemon=True)
    _setup_database()
    t.start()
    return t
