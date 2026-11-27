"""Server-only browser sessions. Xano credentials never enter browser storage."""
from contextlib import contextmanager
from hashlib import sha256
from http.cookies import SimpleCookie, CookieError
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from reflex.config import get_config

COOKIE = 'pharmacy_session'
LIFETIME = 24 * 60 * 60
TICKET_LIFETIME = 60


def digest(value):
    return sha256(value.encode()).hexdigest()


def cookie_id(header):
    try:
        cookie = SimpleCookie()
        cookie.load(header or '')
        value = cookie.get(COOKIE)
        return value.value if value and len(value.value) == 43 else ''
    except CookieError:
        return ''


class SessionStore:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        connection = sqlite3.connect(self.path, timeout=3)
        try:
            os.chmod(self.path, 0o600)
            connection.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, token TEXT NOT NULL, expires REAL NOT NULL,
                    persistent INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS tickets (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL, expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS revoked (
                    token_hash TEXT PRIMARY KEY, expires REAL NOT NULL);
            ''')
            yield connection
            connection.commit()
        finally:
            connection.close()

    def issue(self, token, persistent):
        """Only called immediately after successful login and active identity check."""
        sid, ticket, now = secrets.token_urlsafe(32), secrets.token_urlsafe(32), time.time()
        with self.connection() as db:
            db.execute('DELETE FROM tickets WHERE expires <= ?', (now,))
            db.execute('DELETE FROM sessions WHERE expires <= ?', (now,))
            db.execute('DELETE FROM revoked WHERE expires <= ?', (now,))
            db.execute('INSERT INTO sessions VALUES (?, ?, ?, ?)',
                       (digest(sid), token, now + LIFETIME, int(persistent)))
            db.execute('INSERT INTO tickets VALUES (?, ?, ?)',
                       (digest(ticket), sid, now + TICKET_LIFETIME))
        return sid, ticket

    def exchange(self, ticket):
        if not isinstance(ticket, str) or len(ticket) != 43:
            return None
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT session_id, expires FROM tickets WHERE id = ?', (digest(ticket),)).fetchone()
            db.execute('DELETE FROM tickets WHERE id = ?', (digest(ticket),))
            if not row or row[1] <= time.time():
                return None
            session = db.execute('SELECT expires, persistent FROM sessions WHERE id = ?', (digest(row[0]),)).fetchone()
            if not session or session[0] <= time.time():
                return None
            return row[0], session[0], bool(session[1])

    def token(self, sid):
        if not isinstance(sid, str) or len(sid) != 43:
            return ''
        with self.connection() as db:
            row = db.execute('SELECT token, expires FROM sessions WHERE id = ?', (digest(sid),)).fetchone()
            if not row or row[1] <= time.time():
                return ''
            revoked = db.execute('SELECT 1 FROM revoked WHERE token_hash = ? AND expires > ?',
                                 (digest(row[0]), time.time())).fetchone()
            return '' if revoked else row[0]

    def revoked(self, token):
        if not token or not self.path.exists():
            return False
        with self.connection() as db:
            return db.execute('SELECT 1 FROM revoked WHERE token_hash = ? AND expires > ?',
                              (digest(token), time.time())).fetchone() is not None

    def revoke(self, sid):
        if not sid:
            return
        with self.connection() as db:
            row = db.execute('SELECT token, expires FROM sessions WHERE id = ?', (digest(sid),)).fetchone()
            if row:
                db.execute('INSERT OR REPLACE INTO revoked VALUES (?, ?)', (digest(row[0]), row[1]))
            db.execute('DELETE FROM sessions WHERE id = ?', (digest(sid),))
            db.execute('DELETE FROM tickets WHERE session_id = ?', (sid,))


def store():
    return SessionStore(os.environ.get('PHARMACY_SESSION_DB', str(Path(__file__).resolve().parents[1] / '.sessions' / 'sessions.sqlite3')))


def allowed_origin(request):
    origin = request.headers.get('origin', '').rstrip('/')
    allowed = {str(request.base_url).rstrip('/')}
    allowed.update(value.strip().rstrip('/') for value in os.environ.get('PHARMACY_SESSION_ORIGINS', '').split(',') if value.strip())
    # The configured frontend can use another port on the same site.
    deploy = get_config().deploy_url
    if deploy:
        allowed.add(deploy.rstrip('/'))
    return origin in allowed


def secure_cookie(request):
    if request.url.scheme == 'https':
        return True
    if request.url.hostname in {'localhost', '127.0.0.1', '::1'}:
        return False
    # Remote HTTP must not receive a reusable credential.
    raise ValueError('HTTPS necessário para a sessão.')


async def exchange(request: Request):
    if not allowed_origin(request):
        return JSONResponse({'ok': False}, status_code=403)
    try:
        secure = secure_cookie(request)
        if int(request.headers.get('content-length', '0')) > 1024:
            return JSONResponse({'ok': False}, status_code=400)
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > 1024:
                return JSONResponse({'ok': False}, status_code=413)
            chunks.append(chunk)
        body = json.loads(b''.join(chunks))
        ticket = body.get('ticket') if isinstance(body, dict) else None
        session = store().exchange(ticket)
        if not session:
            return JSONResponse({'ok': False}, status_code=401)
        sid, expires, persistent = session
        response = JSONResponse({'ok': True}, headers={'Cache-Control': 'no-store'})
        response.set_cookie(COOKIE, sid, max_age=max(1, int(expires - time.time())) if persistent else None,
                            httponly=True, secure=secure, samesite='lax', path='/')
        return response
    except (ValueError, json.JSONDecodeError, sqlite3.Error, OSError):
        return JSONResponse({'ok': False}, status_code=400)


async def logout(request: Request):
    if not allowed_origin(request):
        return JSONResponse({'ok': False}, status_code=403)
    store().revoke(cookie_id(request.headers.get('cookie', '')))
    response = JSONResponse({'ok': True}, headers={'Cache-Control': 'no-store'})
    response.delete_cookie(COOKIE, path='/', httponly=True, secure=secure_cookie(request), samesite='lax')
    return response


def api_transformer(app):
    return Starlette(routes=[Route('/auth/session/exchange', exchange, methods=['POST']),
                             Route('/auth/session/logout', logout, methods=['POST']),
                             Mount('/', app=app)])


def browser_request(route, ticket=None):
    """A short-lived one-use exchange ticket is the only browser-visible secret."""
    base = get_config().api_url.rstrip('/')
    body = json.dumps({'ticket': ticket}) if ticket else '{}'
    return '(async()=>{try{const r=await fetch(' + json.dumps(base + route) + ',{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:' + json.dumps(body) + '});return r.ok}catch{return false}})()'
