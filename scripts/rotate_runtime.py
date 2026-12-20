"""Interactive incident response for the single fictional staging runtime login."""
import hashlib
import os
from pathlib import Path
import sys


def validate(new):
    if not 32 <= len(new) <= 128:
        return 'Length outside 32-128 characters'
    if not new.isascii() or not new.isprintable() or new.strip()!=new:
        return 'Non-printable, non-ASCII or edge whitespace'
    return None


def phase(label):
    global current
    current=label
    print('Step - '+label,flush=True)


def retired_rejected(stage, ca, old):
    phase('Retired password rejection')
    try:
        with stage.connect(stage.ROLE,old,ca):
            sys.exit('STOP retired login still accepted. Keep staging stopped.')
    except stage.psycopg.OperationalError as exc:
        if not stage.database_diagnostic(exc).startswith('Password authentication rejected'):
            raise
        print('PASS retired login explicitly rejected')


def rotate(stage, ca, old, new):
    if (stage.ROLE != 'mm_stage_runtime' or old == new or not old
            or not 32 <= len(new) <= 128 or not new.isascii()
            or not new.isprintable() or new.strip() != new):
        raise ValueError()
    phase('Restricted runtime login')
    with stage.connect(stage.ROLE, old, ca) as db:
        phase("Restricted role audit")
        stage.boundary(db, stage.ROLE)
        phase("SCRAM preparation")
        verifier = db.pgconn.encrypt_password(new.encode(), b'mm_stage_runtime', b'scram-sha-256')
        if not verifier.startswith(b'SCRAM-SHA-256$'):
            raise ValueError()
        phase("Runtime password statement")
        db.execute(stage.sql.SQL('ALTER ROLE mm_stage_runtime PASSWORD {}').format(
            stage.sql.Literal(verifier.decode('ascii'))))
        phase("Commit pending")
        db.commit()
        print('Runtime password committed. Do not repeat rotation.', flush=True)
        # Password changes alone leave authenticated sessions usable.
        phase("Existing runtime session retirement")
        rows = db.execute("""
            SELECT pg_catalog.pg_terminate_backend(pid, 5000)
            FROM pg_catalog.pg_stat_activity
            WHERE datname='postgres' AND usename='mm_stage_runtime'
              AND pid<>pg_catalog.pg_backend_pid() AND backend_type='client backend'
        """).fetchall()
        if not all(row[0] for row in rows):
            raise RuntimeError()
        print('Prior runtime backends terminated:', len(rows))
    phase("Fresh runtime verification")
    with stage.connect(stage.ROLE, new, ca):
        print('PASS fresh runtime authentication, TLS, identity and permissions')


def main():
    global stage
    phase('Local preflight')
    if not sys.stdin.isatty() or not sys.flags.isolated or len(sys.argv)!=3 or sys.argv[2] not in ('check','rotate','verify','admin-check','current-check'):
        sys.exit('Use interactive Python -I -B with the CA path and an explicit mode.')
    for key in list(os.environ):
        if key.startswith(('PG','DATABASE_')) or key == 'SSLKEYLOGFILE':
            del os.environ[key]
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'backend'))
    import supabase_stage as stage
    import tkinter as tk
    from tkinter import simpledialog
    ca = Path(sys.argv[1]).resolve(strict=True)
    if hashlib.sha256(ca.read_bytes()).hexdigest() != stage.CA_HASH:
        sys.exit('CA mismatch.')
    phase('Masked local entry')
    root=tk.Tk()
    root.withdraw()
    root.attributes('-topmost',True)
    def ask(label):
        value = simpledialog.askstring('Fictional staging | runtime rotation', label, parent=root, show='*')
        if not value:
            sys.exit('Cancelled before rotation.')
        return value
    if sys.argv[2]=='current-check':
        value=ask('READ ONLY - current runtime password')
        if value!=ask('Confirm the same CURRENT runtime password'):
            sys.exit('Entries differ. No connection attempted.')
        if value!=value.strip() or any(ord(c)<32 or ord(c)==127 for c in value):
            sys.exit('Unexpected whitespace or control character. No connection attempted.')
        phase('Read-only current runtime authentication')
        with stage.connect(stage.ROLE,value,ca) as db:
            db.execute('SET TRANSACTION READ ONLY')
            print('PASS current runtime authentication, TLS, role and permissions. No changes.')
        return
    if sys.argv[2]=='admin-check':
        phase('Read-only project administrator authentication')
        with stage.connect('postgres',ask('Project database password for postgres (read-only check)'),ca) as db:
            db.execute('SET TRANSACTION READ ONLY')
            print('PASS administrator identity and TLS')
        return
    if sys.argv[2] in ('check','verify'):
        value=ask('READ ONLY - proposed NEW runtime password only')
        problem=validate(value)
        if problem:
            print('Original helper would stop BEFORE connecting - '+problem)
        phase('Read-only new runtime login')
        with stage.connect(stage.ROLE,value,ca) as db:
            db.execute('SET TRANSACTION READ ONLY')
            count=db.execute("SELECT count(*) FROM pg_catalog.pg_stat_activity WHERE usename=current_user AND pid<>pg_backend_pid()").fetchone()[0]
            print('PASS new login accepted. Do not rotate again. Other runtime backends:',count)
        if sys.argv[2]=='verify':
            retired_rejected(stage,ca,ask('Retired runtime password for one rejection check'))
        return
    old=ask('Current restricted runtime password for self-rotation and rejection check')
    new = ask('Fresh password manager value for mm_stage_runtime (32-128 printable ASCII)')
    if validate(new) or new==old:
        sys.exit(validate(new) or 'Passwords must differ.')
    if new != ask('Confirm new runtime password and end existing runtime sessions'):
        sys.exit('Confirmation mismatch. No change.')
    rotate(stage, ca, old, new)
    retired_rejected(stage,ca,old)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        detail=type(exc).__name__
        if 'stage' in globals() and isinstance(exc,stage.psycopg.Error):
            detail=stage.database_diagnostic(exc)
        sys.exit('Stopped during '+current+' - '+detail)
