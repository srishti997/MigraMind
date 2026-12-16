"""Isolated fictional sandbox factory; never mounted by the personal app.

Callers supply an already-initialized, exclusively synthetic database engine.
Public hosting remains blocked by render_serve until ingress is reviewed.
"""
import hashlib
import hmac
import json
import secrets
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import (BigInteger, CheckConstraint, Column, Integer, MetaData, String, Table,
                        delete, insert, inspect, select, update)

from .hosted_demo_presets import InvalidTransition, MAX_ACTIONS, PRESETS, SandboxState, transition

metadata = MetaData()
quota = Table('hosted_sandbox_quota', metadata,
    Column('id', Integer, primary_key=True), Column('generation', Integer, nullable=False),
    Column('window', BigInteger, nullable=False), Column('created', Integer, nullable=False),
    Column('request_window', BigInteger, nullable=False), Column('requests', Integer, nullable=False),
    CheckConstraint('id = 1'), CheckConstraint('created >= 0 AND created <= 20'),
    CheckConstraint('requests >= 0 AND requests <= 600'))
sessions = Table('hosted_sandbox_sessions', metadata,
    Column('token_hash', String(64), primary_key=True), Column('csrf_hash', String(64), nullable=False),
    Column('expires', BigInteger, nullable=False, index=True), Column('revoked', Integer, nullable=False),
    Column('version', Integer, nullable=False), Column('actions', Integer, nullable=False),
    Column('records', String(1024), nullable=False),
    CheckConstraint('actions >= 0 AND actions <= 24'), CheckConstraint('revoked IN (0, 1)'))

MAX_SESSIONS = 1000
MAX_BODY = 256
SESSION_SECONDS = 3600
COOKIE = '__Host-migramind_sandbox'


def assert_synthetic_target(engine):
    """Reject ordinary target names before connecting; naming is not provenance."""
    name = engine.url.database or ''
    dialect = engine.url.get_backend_name()
    if dialect == 'sqlite':
        if name not in ('', ':memory:') and 'synthetic' not in Path(name).name.lower():
            raise ValueError('Explicit synthetic SQLite target required')
    elif dialect == 'postgresql':
        if (not name.endswith('_sandbox_synthetic_demo') or not engine.url.host
                or engine.url.get_driver_name() != 'psycopg'
                or engine.url.query.get('sslmode') != 'verify-full'):
            raise ValueError('Dedicated sandbox synthetic database required')
    else:
        raise ValueError('Unsupported synthetic database dialect')


def assert_no_personal_tables(engine):
    tables = set(inspect(engine).get_table_names())
    allowed = {'hosted_sandbox_quota', 'hosted_sandbox_sessions', 'hosted_sandbox_alembic_version'}
    if tables - allowed:
        raise ValueError('Sandbox database must not contain other application tables')


def digest(value):
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def initialize_synthetic_schema(engine):
    """Explicit operator-only initializer; never invoked by app startup."""
    assert_synthetic_target(engine)
    assert_no_personal_tables(engine)
    metadata.create_all(engine)
    with engine.begin() as conn:
        if conn.execute(select(quota.c.id).where(quota.c.id == 1)).first() is None:
            conn.execute(insert(quota).values(id=1, generation=0, window=0, created=0, request_window=0, requests=0))


@contextmanager
def locked(engine, table, where):
    """Atomic write lock: SQLite serializes writers; PostgreSQL locks the row."""
    with engine.begin() as conn:
        column = table.c.version if table is sessions else table.c.generation
        result = conn.execute(update(table).where(where).values({column: column + 1}))
        yield conn, result.rowcount


def create_sandbox_app(engine, *, origin, clock=time.time):
    """Inject explicit database and exact HTTPS origin; never use app.main."""
    assert_synthetic_target(engine)
    assert_no_personal_tables(engine)
    from urllib.parse import urlsplit
    parsed = urlsplit(origin)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or parsed.netloc != parsed.hostname:
        raise ValueError('An exact HTTPS origin without a port is required')
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware('http')
    async def boundary(request, call_next):
        if request.url.scheme != 'https' or request.url.hostname != parsed.hostname:
            return JSONResponse({'detail': 'Unavailable'}, status_code=400, headers={'Cache-Control':'no-store'})
        if request.headers.get('origin') != origin:
            return JSONResponse({'detail': 'Forbidden'}, status_code=403, headers={'Cache-Control':'no-store'})
        length = request.headers.get('content-length')
        if length and (not length.isdigit() or int(length) > MAX_BODY):
            return JSONResponse({'detail': 'Request too large'}, status_code=413, headers={'Cache-Control':'no-store'})
        if request.method in ('POST', 'PUT', 'DELETE'):
            chunks = bytearray()
            async for chunk in request.stream():
                chunks.extend(chunk)
                if len(chunks) > MAX_BODY:
                    return JSONResponse({'detail': 'Request too large'}, status_code=413, headers={'Cache-Control':'no-store'})
            request._body = bytes(chunks)
        try:
            with locked(engine, quota, quota.c.id == 1) as (conn, count):
                if count != 1: return JSONResponse({'detail':'Unavailable'}, 503, headers={'Cache-Control':'no-store'})
                q = conn.execute(select(quota).where(quota.c.id == 1)).mappings().one()
                minute = int(clock()) // 60
                used = q['requests'] if q['request_window'] == minute else 0
                if used >= 600: return JSONResponse({'detail':'Capacity reached'}, 429, headers={'Cache-Control':'no-store'})
                conn.execute(update(quota).where(quota.c.id == 1).values(request_window=minute, requests=used+1))
            response = await call_next(request)
        except Exception:
            response = JSONResponse({'detail': 'Unavailable'}, status_code=503)
        response.headers['Cache-Control'] = 'no-store'
        return response

    def token(request):
        raw = request.cookies.get(COOKIE, '')
        if not raw or len(raw) > 128 or not raw.isascii(): return None
        return digest(raw)

    def valid(conn, request, csrf=True):
        key = token(request)
        if not key: return None
        row = conn.execute(select(sessions).where(sessions.c.token_hash == key)).mappings().first()
        if not row or row['revoked'] or row['expires'] <= int(clock()): return None
        if csrf:
            supplied = request.headers.get('x-sandbox-csrf', '')
            if not supplied or len(supplied) > 128 or not supplied.isascii() or not hmac.compare_digest(digest(supplied), row['csrf_hash']): return None
        return row

    async def body(request):
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result: raise ValueError('Duplicate key')
                result[key] = value
            return result
        try:
            if request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json': return None
            return json.loads(await request.body(), object_pairs_hook=unique)
        except (ValueError, UnicodeDecodeError): return None

    @app.post('/sandbox/session')
    async def start(request: Request):
        if await body(request) != {}: return JSONResponse({'detail': 'Invalid request'}, 422)
        if token(request):
            with engine.connect() as conn:
                if valid(conn, request, csrf=False): return JSONResponse({'detail': 'Session already active'}, 409)
        now = int(clock()); raw = secrets.token_urlsafe(32); csrf = secrets.token_urlsafe(32)
        with locked(engine, quota, quota.c.id == 1) as (conn, count):
            if count != 1: return JSONResponse({'detail': 'Unavailable'}, 503)
            conn.execute(delete(sessions).where(sessions.c.expires <= now))
            q = conn.execute(select(quota).where(quota.c.id == 1)).mappings().one()
            window = now // 60
            used = q['created'] if q['window'] == window else 0
            if used >= 20 or len(conn.execute(select(sessions.c.token_hash).limit(MAX_SESSIONS)).all()) >= MAX_SESSIONS:
                return JSONResponse({'detail': 'Capacity reached'}, 429)
            conn.execute(update(quota).where(quota.c.id == 1).values(window=window, created=used + 1))
            conn.execute(insert(sessions).values(token_hash=digest(raw), csrf_hash=digest(csrf), expires=now+SESSION_SECONDS, revoked=0, version=0, actions=0, records='[]'))
        response = JSONResponse({'csrf_token': csrf, 'expires_in': SESSION_SECONDS, 'fictional': True})
        response.set_cookie(COOKIE, raw, max_age=SESSION_SECONDS, secure=True, httponly=True, samesite='strict', path='/')
        return response

    @app.get('/sandbox/records')
    async def records(request: Request):
        with engine.connect() as conn:
            row = valid(conn, request)
            if not row: return JSONResponse({'detail': 'Unauthorized'}, 401)
            entries = json.loads(row['records'])
            return {'records': [dict(id=e['id'], preset=e['preset'], kind=PRESETS[e['preset']][0], label=PRESETS[e['preset']][1]) for e in entries], 'actions_used': row['actions'], 'fictional': True}

    async def mutate(request, operation):
        payload = await body(request)
        shapes = {'create': {'preset'}, 'update': {'id', 'preset'}, 'delete': {'id'}, 'reset': set(), 'revoke': set()}
        if type(payload) is not dict or set(payload) != shapes[operation] or any(type(v) is not str or len(v) > 64 or not v.isascii() for v in payload.values()):
            return JSONResponse({'detail': 'Invalid request'}, 422)
        key = token(request)
        if not key: return JSONResponse({'detail': 'Unauthorized'}, 401)
        with locked(engine, sessions, sessions.c.token_hash == key) as (conn, count):
            row = valid(conn, request)
            if count != 1 or not row: return JSONResponse({'detail': 'Unauthorized'}, 401)
            if row['actions'] >= MAX_ACTIONS and operation != 'revoke': return JSONResponse({'detail': 'Action limit reached'}, 429)
            entries = json.loads(row['records']); state = SandboxState(tuple(e['preset'] for e in entries), row['actions'])
            target = next((i for i,e in enumerate(entries) if e['id'] == payload.get('id')), None)
            try:
                if operation == 'create':
                    transition(state, {'action': 'add', 'preset': payload['preset']})
                    entries.append({'id': secrets.token_urlsafe(16), 'preset': payload['preset']})
                elif operation in ('update', 'delete'):
                    if target is None: return JSONResponse({'detail': 'Not found'}, 404)
                    transition(state, {'action': 'remove', 'preset': entries[target]['preset']})
                    if operation == 'delete': entries.pop(target)
                    else:
                        if payload['preset'] not in PRESETS: raise InvalidTransition('Invalid preset')
                        entries[target]['preset'] = payload['preset']
                elif operation == 'reset': entries = []
                next_actions = min(MAX_ACTIONS, row['actions']+1)
                conn.execute(update(sessions).where(sessions.c.token_hash == key).values(records=json.dumps(entries, separators=(',', ':')), actions=next_actions, revoked=int(operation == 'revoke')))
            except (InvalidTransition, KeyError): return JSONResponse({'detail': 'Invalid request'}, 422)
        response = JSONResponse({'ok': True, 'actions_used': next_actions})
        if operation == 'revoke': response.delete_cookie(COOKIE, path='/', secure=True, httponly=True, samesite='strict')
        return response

    @app.post('/sandbox/records')
    async def create(request: Request): return await mutate(request, 'create')
    @app.put('/sandbox/records')
    async def edit(request: Request): return await mutate(request, 'update')
    @app.delete('/sandbox/records')
    async def remove(request: Request): return await mutate(request, 'delete')
    @app.post('/sandbox/reset')
    async def reset(request: Request): return await mutate(request, 'reset')
    @app.post('/sandbox/revoke')
    async def revoke(request: Request): return await mutate(request, 'revoke')
    return app
