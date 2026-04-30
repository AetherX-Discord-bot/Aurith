import sqlite3
import flask
from dependants.reply import reply

unusedcodes = set()
conn = sqlite3.connect('database.db')
cursor = conn.cursor()

def verify_code(code):
    try:
        float(code)
        return True
    except ValueError:
        return False

def oauth(code, ctx=None):
    global unusedcodes
    ctx = ctx or {}
    username = ctx.get('username', 'unknown')
    platform = ctx.get('platform', 'unknown')
    if username not in ["Lmutt090", "Evil_Bee12", "virt"]:
        return

    if platform not in ["Discord", "Fluxer"]:
        try:
            user = cursor.execute('SELECT * FROM users WHERE AUusername=?', (username,)).fetchone()
        except Exception as e:
            print(f"Error occurred while fetching user: {e}")
            reply(f"[Auth Plugin] Error occurred while fetching user information for {username}")
            return
    else:
        reply(f"[Auth Plugin] OAuth is not available for platform {platform}...")
        return
    if not user:
        reply(f"[Auth Plugin] No user found for {username}")
        return

    if code in unusedcodes:
        reply(f"[Auth Plugin] Code is already used...")
    elif not code:
        reply(f"[Auth Plugin] No code provided. Please provide a code after the command.")
    else:
        if verify_code(code):
            unusedcodes.add(f"{username}: {code}")
            reply("[Auth Plugin] You have added the code, once it is used, it will be deleted.")
        else:
            reply(f"[Auth Plugin] Invalid code.")

def webserver():
    global unusedcodes
    app = flask.Flask(__name__)

    @app.route('/auth')
    def auth_endpoint():
        data = flask.request.json
        code = data.get('code')
        username = data.get('username')

        if not code or not username:
            return flask.jsonify({"error": "Missing code or username"}), 400

        if verify_code(code):
            if f"{username}:{code}" in unusedcodes:
                unusedcodes.remove(f"{username}:{code}")
                return flask.jsonify({"message": "Code accepted", "username": username, "note": f"Please contact https://aurith.aether-x.org/api/user/{username} for their information"}), 200
            else:
                return flask.jsonify({"error": "Code not found or already used"}), 400
        else:
            return flask.jsonify({"error": "Invalid code"}), 400

    app.run(port=5959)