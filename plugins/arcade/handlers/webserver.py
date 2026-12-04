import sqlite3
from flask import Flask, jsonify, request
import requests
import threading
import os
import secrets
import time
import asyncio
import json
class connections(Exception):
    pass

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

def _database_connect():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    return conn, cursor

def _askdb(cursor, user, discord):
    if discord:
        exists = cursor.execute("SELECT * FROM arcade WHERE did=?", (user,)).fetchone()
    else:
        exists = cursor.execute("SELECT * FROM arcade WHERE username=?", (user,)).fetchone()
    if exists:
        return exists

def _datahandle(user, type=None, action=4):
    conn, cursor = _database_connect()
    if not type:
        discord = False
    elif type.lower().strip() == "discord":
        discord = True
    else:
        discord = False
    data = _askdb(cursor, user, discord)
    if action == 4:
        conn.close()
        if data:
            return True
        else:
            return False
    if action == 1:
        if data:
            return data
        else:
            raise KeyError(f"User '{user}' not found, use _datahandle(user, False, 4) before checking this")

# -------- Flask API --------

@app.route("/write/<string:user>", method="POST")
def write(user):
    start = time.perf_counter()
    type = request.headers.get("type") or None
    if not _datahandle(user, type):
        return jsonify({
            "user": user,
            "status": 404,
            "reason": "Please create the user first",
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 404
    updated = None
    try:
        data = request.get_json()
    except:
        data = None
    if not data:
        return jsonify({
            "user": user,
            "status": 400,
            "reason": "No data",
            "data": data,
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 400
    if data["inventory"]:
        updated = f"{updated} inventory"
    if data["tokens"]:
        updated = f"{updated} tokens"
    return jsonify({
        "user": user,
        "status": 200,
        "recieved": data,
        "updated": updated,
        "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
    })

@app.route("/get/<string:user>", method="GET")
def get(user):
    start = time.perf_counter()
    type = request.headers.get("type") or None
    if not _datahandle(user, type):
        return jsonify({
            "user": user,
            "status": 404,
            "reason": "Please create the user first",
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 404
    data = _datahandle(user, type, 1)
    return jsonify({
        "user": user,
        "status": 200,
        "tokens": data["tokens"],
        "inventory": data["inventory"],
        "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
    })

@app.route("/create/<string:user>", method="POST")
def create(user):
    start = time.perf_counter()
    type = request.headers.get("type") or None
    if _datahandle(user, type):
        return jsonify({
            "user": user,
            "status": 409,
            "reason": "The user already exists",
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 409
    try:
        data = request.get_json()
    except:
        data = "NONE GIVEN, DEFAULT DATA"
    return jsonify({
        "user": user,
        "status": 200,
        "data": data,
        "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
    })

@app.route("/check/<string:user>", method="GET")
def check(user):
    start = time.perf_counter()
    type = request.headers.get("type") or None
    status = _datahandle(user, type)
    if status:
        return jsonify({
            "user": user,
            "status": status,
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 200
    else:
        return jsonify({
            "user": user,
            "status": status,
            "execution_time_ms": round((time.perf_counter() - start) * 1000, 3)
        }), 404


# -------- Threaded Flask --------

def startthestinkyasfwebserverforthearcadegrrr():
    """Run Flask in a daemon thread so it doesn't block Discord."""

    t = threading.Thread(
        target=lambda: app.run(
            host="0.0.0.0",
            port=28944,
            debug=False,
            use_reloader=False
        ),
        daemon=True
    )

    t.start()
    return t


# -------- Bot runner --------

def the50thserverimadeandineedtokeeprenamingstuffsoeachfunctionhasadifferentnamecolensobcolen():
    flask_thread = startthestinkyasfwebserverforthearcadegrrr()

    return flask_thread