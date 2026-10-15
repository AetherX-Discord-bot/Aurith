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
def _get_user_data(user):
    requests.get(f"http://localhost:7871/user/{user}", headers={'User-Agent': 'Auth-Internal-Aurith', 'token': 'placeholder'})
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
        app.run(host='0.0.0.0', port=balls, debug=False, use_reloader=False)

    t = threading.Thread(target=run_app, daemon=True)
    t.start()
    return t