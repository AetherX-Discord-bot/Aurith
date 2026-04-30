import time
import secrets
import sqlite3
import socket
import threading
from collections import deque
import flask
import requests
from flask import request, make_response, jsonify, render_template_string
import random
from dependants.reply import reply
from plugins.auth.auth import unusedcodes

DATABASE_FILE = "rp_database.db"
LOGIN_EXPIRE_SECONDS = 30 * 24 * 60 * 60  # 30 days
SESSION_COOKIE_NAME = "rp_token"
CHAT_TCP_HOST = "104.236.25.60"
CHAT_TCP_PORT = 4040
MESSAGE_HISTORY_SIZE = 200
message_history = deque(maxlen=MESSAGE_HISTORY_SIZE)
message_history_lock = threading.Lock()
tcp_listener_event = threading.Event()


def _db_connect():
    return sqlite3.connect(DATABASE_FILE)


def setup():
    """Initialize the RP database tables."""
    print("[RP Plugin] Setting up...")
    conn = _db_connect()
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS rp_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        charname TEXT,
                        owner TEXT,
                        created_at INTEGER DEFAULT (strftime('%s','now'))
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS logins (
                        token TEXT PRIMARY KEY,
                        username TEXT,
                        created_at INTEGER,
                        expires_at INTEGER,
                        verified INTEGER DEFAULT 0,
                        code TEXT
                    )''')
    cursor.execute('PRAGMA table_info(logins)')
    columns = [row[1] for row in cursor.fetchall()]
    if 'code' not in columns:
        cursor.execute('ALTER TABLE logins ADD COLUMN code TEXT')
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE,
                        send_messages_as_user INTEGER DEFAULT 0,
                        send_messages_as_char INTEGER DEFAULT 1
                    )''')
    conn.commit()
    conn.close()


def _create_or_get_user(username):
    conn = _db_connect()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, send_messages_as_user, send_messages_as_char FROM users WHERE username=?', (username,))
    row = cursor.fetchone()
    if row:
        conn.close()
        return {
            'id': row[0],
            'username': row[1],
            'send_messages_as_user': bool(row[2]),
            'send_messages_as_char': bool(row[3])
        }

    cursor.execute(
        'INSERT INTO users (username, send_messages_as_user, send_messages_as_char) VALUES (?, ?, ?)',
        (username, 1, 1)
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return {
        'id': user_id,
        'username': username,
        'send_messages_as_user': True,
        'send_messages_as_char': True
    }


def _create_login_session(username, code=None):
    token = secrets.token_urlsafe(24)
    now_ts = int(time.time())
    expires_at = now_ts + LOGIN_EXPIRE_SECONDS
    conn = _db_connect()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO logins (token, username, created_at, expires_at, code) VALUES (?, ?, ?, ?, ?)',
        (token, username, now_ts, expires_at, code)
    )
    conn.commit()
    conn.close()
    return token


def _get_login(token):
    if not token:
        return None
    conn = _db_connect()
    cursor = conn.cursor()
    cursor.execute('SELECT token, username, created_at, expires_at, verified, code FROM logins WHERE token=?', (token,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        'token': row[0],
        'username': row[1],
        'created_at': row[2],
        'expires_at': row[3],
        'verified': bool(row[4]),
        'code': row[5]
    }


def _mark_verified(token):
    conn = _db_connect()
    cursor = conn.cursor()
    new_expires = int(time.time()) + 60 * 60 * 24
    cursor.execute('UPDATE logins SET verified=1, expires_at=? WHERE token=?', (new_expires, token))
    conn.commit()
    conn.close()


def _check_for_auth_code(username, code=None):
    if not code:
        return False
    try:
        response = requests.post('http://localhost:5959/auth', json={'username': username, 'code': str(code)})
        return response.status_code == 200
    except Exception:
        return False


def _send_chat(content, alias):
    if not alias:
        return False
    reply(f"{alias}: {content}", False, True)
    return True


def _append_chat_message(message):
    with message_history_lock:
        message_history.append(message)


def _get_chat_history():
    with message_history_lock:
        return list(message_history)


def _get_aliases(username):
    aliases = [username]
    conn = _db_connect()
    cursor = conn.cursor()
    cursor.execute('SELECT charname FROM rp_data WHERE owner=? AND charname IS NOT NULL AND charname <> ""', (username,))
    rows = cursor.fetchall()
    conn.close()
    for row in rows:
        alias = row[0]
        if alias and alias not in aliases:
            aliases.append(alias)
    return aliases


def _run_tcp_listener():
    while tcp_listener_event.is_set():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.settimeout(5.0)
                sock.connect((CHAT_TCP_HOST, CHAT_TCP_PORT))
                sock.settimeout(1.0)
                _append_chat_message("[RP] Connected to chat server.")
                buffer = ""
                while tcp_listener_event.is_set():
                    try:
                        data = sock.recv(4096)
                        if not data:
                            break
                        buffer += data.decode("utf-8", errors="ignore")
                        while "\n" in buffer:
                            line, buffer = buffer.split("\n", 1)
                            line = line.strip()
                            if line:
                                _append_chat_message(line)
                    except socket.timeout:
                        continue
        except Exception as e:
            _append_chat_message(f"[RP] Chat TCP connection error: {e}")
            time.sleep(2)


def _render_page(message=''):
    return render_template_string('''
    <html>
      <head>
        <style>
          body { font-family: Arial, sans-serif; margin: 20px; }
          #chatBox { white-space: pre-wrap; border: 1px solid #ccc; height: 320px; overflow-y: auto; padding: 10px; background: #fafafa; margin-top: 16px; }
          label { display: block; margin: 8px 0; }
          #sendForm { margin-top: 16px; }
        </style>
      </head>
      <body>
        <h1>RP Login Portal</h1>
        <p>{{ message }}</p>

        <form method="post" action="/rp/login">
          <label>Username: <input name="username" required></label>
          <label>Character name (optional): <input name="charname"></label>
          <button type="submit">Start login</button>
        </form>

        <hr>
        <div id="status">
          <p>Once you submit, this page will poll every second for auth approval.</p>
        </div>

        <div id="chatBox"></div>

        <div id="sendForm" style="display: none;">
          <h2>Send a chat message</h2>
          <label>Alias:
            <select id="aliasSelect"></select>
          </label>
          <label>Message:
            <input id="messageInput" size="80" required>
          </label>
          <button type="button" id="sendButton">Send</button>
        </div>

        <script>
          const statusEl = document.getElementById('status');
          const sendForm = document.getElementById('sendForm');
          const chatBox = document.getElementById('chatBox');
          const aliasSelect = document.getElementById('aliasSelect');
          const messageInput = document.getElementById('messageInput');

          function setStatus(text, isError = false) {
            statusEl.innerHTML = `<p${isError ? ' style="color:red;"' : ''}>${text}</p>`;
          }

          function renderChat(messages) {
            chatBox.innerText = messages.join('\n');
            chatBox.scrollTop = chatBox.scrollHeight;
          }

          function loadMessages() {
            fetch('/rp/messages', { credentials: 'include' })
              .then(resp => resp.json())
              .then(data => {
                if (Array.isArray(data.messages)) {
                  renderChat(data.messages);
                }
              })
              .catch(() => {
                // ignore until authenticated or server ready
              });
          }

          function loadAliases() {
            fetch('/rp/aliases', { credentials: 'include' })
              .then(resp => resp.json())
              .then(data => {
                if (Array.isArray(data.aliases) && data.aliases.length) {
                  aliasSelect.innerHTML = '';
                  data.aliases.forEach(alias => {
                    const option = document.createElement('option');
                    option.value = alias;
                    option.textContent = alias;
                    aliasSelect.appendChild(option);
                  });
                }
              })
              .catch(() => {
                aliasSelect.innerHTML = '';
              });
          }

          function updateFormState(data) {
            if (data.status === 'verified') {
              setStatus('Authenticated! You may now send messages from the box below.');
              sendForm.style.display = 'block';
              loadAliases();
            } else if (data.status === 'expired') {
              setStatus('Login expired. Please refresh and try again.', true);
              sendForm.style.display = 'none';
            } else if (data.status === 'pending') {
              setStatus(`Waiting for auth code... ${data.expires_in} seconds remaining.`);
              sendForm.style.display = 'none';
            } else if (data.status === 'missing') {
              setStatus('No active login session. Please login above.');
              sendForm.style.display = 'none';
            }
          }

          function pollStatus() {
            fetch('/rp/status', { credentials: 'include' })
              .then(resp => resp.json())
              .then(updateFormState)
              .catch(() => {
                setStatus('Unable to contact RP server.', true);
              });
          }

          function sendMessage() {
            const alias = aliasSelect.value;
            const message = messageInput.value.trim();
            if (!alias) {
              setStatus('Please choose an alias before sending.', true);
              return;
            }
            if (!message) {
              setStatus('Message is required.', true);
              return;
            }

            fetch('/rp/send', {
              method: 'POST',
              credentials: 'include',
              headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
              body: new URLSearchParams({ alias, message })
            })
              .then(resp => resp.json())
              .then(data => {
                if (data.status === 'sent') {
                  messageInput.value = '';
                  loadMessages();
                } else if (data.error) {
                  setStatus(data.error, true);
                }
              })
              .catch(() => {
                setStatus('Failed to send message.', true);
              });
          }

          document.getElementById('sendButton').addEventListener('click', sendMessage);
          setInterval(pollStatus, 1000);
          setInterval(loadMessages, 2000);
          pollStatus();
          loadMessages();
        </script>
      </body>
    </html>
    ''', message=message)


def run_rp_server():
    """Run the RP plugin's web server."""
    app = flask.Flask(__name__)

    @app.route('/rp', methods=['GET'])
    def rp_home():
        return _render_page('Enter your username and create or resume an RP session.')

    @app.route('/rp/login', methods=['POST'])
    def rp_login():
        username = request.form.get('username', '').strip()
        charname = request.form.get('charname', '').strip()
        code = random.randint(1000, 9999)
        if request.form.get('owner'):
            owner = request.form.get('owner', '').strip()
        else:
            owner = username

        if not username:
            return _render_page('Username is required.'), 400

        _create_or_get_user(username)
        token = _create_login_session(username, code)
        response = make_response(_render_page(f'Login started. Please send your `.aauth {code}` in chat now.'))
        response.set_cookie(SESSION_COOKIE_NAME, token, max_age=60 * 60 * 24)

        if charname and owner:
            conn = _db_connect()
            cursor = conn.cursor()
            cursor.execute('INSERT INTO rp_data (charname, owner) VALUES (?, ?)', (charname, owner))
            conn.commit()
            conn.close()

        return response

    @app.route('/rp/status', methods=['GET'])
    def rp_status():
        token = request.cookies.get(SESSION_COOKIE_NAME)
        session = _get_login(token)
        if not session:
            return jsonify({'status': 'missing'})

        now_ts = int(time.time())
        if not session['verified'] and session['expires_at'] < now_ts:
            return jsonify({'status': 'expired'})

        if not session['verified'] and _check_for_auth_code(session['username'], session['code']):
            _mark_verified(session['token'])
            _send_chat(f"User {session['username']} has authenticated successfully.")
            return jsonify({'status': 'verified'})

        if session['verified']:
            return jsonify({'status': 'verified'})

        return jsonify({
            'status': 'pending',
            'expires_in': max(0, session['expires_at'] - now_ts)
        })

    @app.route('/rp/aliases', methods=['GET'])
    def rp_aliases():
        token = request.cookies.get(SESSION_COOKIE_NAME)
        session = _get_login(token)
        if not session or not session['verified']:
            return jsonify({'aliases': []}), 401
        return jsonify({'aliases': _get_aliases(session['username'])})

    @app.route('/rp/messages', methods=['GET'])
    def rp_messages():
        token = request.cookies.get(SESSION_COOKIE_NAME)
        session = _get_login(token)
        if not session:
            return jsonify({'messages': []}), 401
        return jsonify({'messages': _get_chat_history()})

    @app.route('/rp/send', methods=['POST'])
    def rp_send():
        token = request.cookies.get(SESSION_COOKIE_NAME)
        session = _get_login(token)
        if not session or not session['verified']:
            return jsonify({'error': 'Not authenticated or session expired.'}), 401

        message = request.form.get('message', '').strip()
        alias = request.form.get('alias', '').strip()
        if not message:
            return jsonify({'error': 'Message is required.'}), 400
        if not alias:
            return jsonify({'error': 'Alias is required.'}), 400

        conn = _db_connect()
        cursor = conn.cursor()
        cursor.execute('SELECT send_messages_as_user FROM users WHERE username=?', (session['username'],))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return jsonify({'error': 'User not found.'}), 404

        valid_aliases = _get_aliases(session['username'])
        if alias not in valid_aliases:
            return jsonify({'error': 'Invalid alias selected.'}), 400

        if not _send_chat(message, alias):
            return jsonify({'error': 'Failed to send message.'}), 500
        return jsonify({'status': 'sent'})

    @app.route('/rp/data', methods=['GET'])
    def get_rp_data():
        conn = _db_connect()
        cursor = conn.cursor()
        cursor.execute('SELECT charname, owner FROM rp_data')
        rows = cursor.fetchall()
        conn.close()
        data = [{'charname': row[0], 'owner': row[1]} for row in rows]
        return jsonify(data), 200

    tcp_listener_event.set()
    threading.Thread(target=_run_tcp_listener, daemon=True).start()
    app.run(port=5960, debug=False)
