param(
    [string]$CaFile = (Join-Path $env:TEMP 'migramind-19a-prod-ca-2021.crt'),
    [string]$Python = (Join-Path $env:TEMP 'migramind-18-439ad30f\Scripts\python.exe'),
    [switch]$TlsOnly
)
$ErrorActionPreference = 'Stop'
$CaFile = (Resolve-Path -LiteralPath $CaFile).ProviderPath
$probe = @'
import os, sys, hashlib, socket, ssl, getpass, warnings
from pathlib import Path
for k in list(os.environ):
    if k.startswith('PG') or k == 'SSLKEYLOGFILE':
        del os.environ[k]
import psycopg

host = 'aws-1-ap-south-1.pooler.supabase.com'
user = 'postgres.zjyosulvhwfdtxvwnjqw'
ca = Path(sys.argv[1])
phase = 'CA validation'
try:
    if hashlib.sha256(ca.read_bytes()).hexdigest() != '700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7':
        raise SystemExit('Unexpected CA file. Verify the dashboard certificate before continuing.')
    phase = 'DNS / TCP / TLS'
    ctx = ssl.create_default_context(cafile=str(ca))
    with socket.create_connection((host, 5432), timeout=8) as sock:
        sock.sendall(bytes.fromhex('0000000804d2162f'))
        if sock.recv(1) != b'S':
            raise SystemExit('Pooler declined TLS.')
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            print('Verified',host,tls.version(),flush=True)
    if sys.argv[2] == 'True':
        sys.exit(0)
    if not sys.stdin.isatty():
        raise SystemExit('Interactive console required.')
    warnings.simplefilter('error', getpass.GetPassWarning)
    phase = 'hidden input'
    password = getpass.getpass('Supabase staging database password (hidden): ')
    if not password:
        raise SystemExit('Cancelled.')
    phase = 'Psycopg login'
    try:
        db = psycopg.connect(host=host, port=5432, user=user, dbname='postgres',
            password=password, sslmode='verify-full', sslrootcert=str(ca),
            gssencmode='disable', connect_timeout=8, prepare_threshold=None, autocommit=True)
    finally:
        del password
    with db:
        phase = 'verified read-only metadata'
        if not db.pgconn.ssl_in_use or db.info.host != host or db.info.user != user:
            raise SystemExit('Unexpected connection identity or TLS state.')
        db.execute('BEGIN READ ONLY')
        try:
            db.execute('SET LOCAL statement_timeout = 5000')
            row = db.execute('''
                SELECT current_database(), current_user, session_user,
                       current_setting('transaction_read_only'), current_setting('server_version'),
                       has_database_privilege('public', current_database(), 'TEMP'),
                       has_database_privilege('public', current_database(), 'CREATE'),
                       EXISTS (SELECT FROM pg_namespace WHERE has_schema_privilege('public',oid,'CREATE')),
                       EXISTS (SELECT FROM pg_roles WHERE rolname='mm_stage_migrator'),
                       EXISTS (SELECT FROM pg_roles WHERE rolname='mm_stage_runtime')
            ''').fetchone()
            if row[:4] != ('postgres','postgres','postgres','on'):
                raise SystemExit('Unexpected database, SQL role or transaction mode.')
            print('Database postgres | SQL role postgres | read-only | PostgreSQL',row[4])
            print('Psycopg client TLS active with verify-full')
            print('PUBLIC privileges (TEMP, database CREATE, any schema CREATE)',row[5:8])
            print('Existing roles (migrator, runtime)',row[8:])
        finally:
            db.execute('ROLLBACK')
except Exception as exc:
    sys.exit('Failed during '+phase+' ('+type(exc).__name__+'). No fallback attempted.')
'@
& $Python -I -c $probe $CaFile ($TlsOnly.IsPresent.ToString())
if ($LASTEXITCODE -ne 0) { throw 'Staging connectivity check failed.' }
