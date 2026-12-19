"""Private workstation regression. Disposable operator keys and real TLS, no database."""
import importlib.util
from pathlib import Path
import secrets
import socket
import ssl
import threading
import time

import pytest
import uvicorn
from app.stage_host import HOSTNAME, Tunnel, listener
from starlette.responses import Response


def test_replaced_client_only(tmp_path):
    path=Path(__file__).resolve().parents[2]/'scripts/stage_identity.py'
    spec=importlib.util.spec_from_file_location('identity',path)
    kit=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kit)
    old,new=tmp_path/'previous',tmp_path/'current'
    password=secrets.token_hex(32).encode()
    kit.generate(old,password)
    kit.generate(new,password,previous=old)
    assert (old/'server-ca.pem').read_bytes()==(new/'server-ca.pem').read_bytes()
    calls=[]

    async def page(scope, receive, send):
        calls.append(scope['path'])
        await Response('stage-ok')(scope,receive,send)

    config=listener(Tunnel(page,secrets.token_hex(32)),new/'host')
    service=uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        address=sock.getsockname()
        worker=threading.Thread(target=service.run,kwargs={'sockets':[sock]},daemon=True)
        worker.start()
        try:
            for _ in range(200):
                if service.started:
                    break
                time.sleep(.025)
            assert service.started

            def request(directory):
                ctx=ssl.create_default_context(cafile=str(old/'server-ca.pem'))
                if directory:
                    _,key,cert,_=kit.verify_kit(directory,directory/'host',password)
                    pem=directory/'temporary.pem'
                    pem.write_bytes(cert.public_bytes(kit.ser.Encoding.PEM)+key.private_bytes(
                        kit.ser.Encoding.PEM,kit.ser.PrivateFormat.PKCS8,kit.ser.BestAvailableEncryption(password)))
                    ctx.load_cert_chain(str(pem),password=password)
                with socket.create_connection(address,timeout=4) as raw:
                    with ctx.wrap_socket(raw,server_hostname=HOSTNAME) as tls:
                        tls.sendall(b'GET / HTTP/1.1\r\nHost: stage.localhost\r\nConnection: close\r\n\r\n')
                        return tls.makefile('rb').read()

            for rejected in [None,old]:
                try:
                    assert request(rejected)==b''
                except (ConnectionError,ssl.SSLError):
                    pass
                assert not calls
            assert b'stage-ok' in request(new)
            assert calls==['/']
        finally:
            service.should_exit=True
            worker.join(5)


def test_mailbox_replacement_preserves_installed_client(tmp_path):
    path=Path(__file__).resolve().parents[2]/'scripts/stage_identity.py'
    spec=importlib.util.spec_from_file_location('identity',path)
    kit=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kit)
    original=secrets.token_hex(24).encode()
    password=secrets.token_hex(24).encode()
    root=tmp_path/'kit'
    kit.generate(root,original)
    host=root/'host'
    archive=(root/'operator.p12').read_bytes()
    key=kit.rsa.generate_private_key(public_exponent=65537,key_size=3072)
    (root/'mail-private.pem').write_bytes(key.private_bytes(
        kit.ser.Encoding.PEM,kit.ser.PrivateFormat.PKCS8,kit.ser.BestAvailableEncryption(password)))
    (host/'mail-public.pem').write_bytes(key.public_key().public_bytes(
        kit.ser.Encoding.PEM,kit.ser.PublicFormat.SubjectPublicKeyInfo))
    _,authority=kit.verify_public_files(root,host)
    assert kit.unlock_mailbox(root,password,host).public_key()==key.public_key()
    with pytest.raises(kit.UnlockError):
        kit.unlock_mailbox(root,original,host)
    assert (root/'operator.p12').read_bytes()==archive
    _,cert,_=kit.pkcs12.load_key_and_certificates(archive,original)
    cert.verify_directly_issued_by(authority)


def test_runtime_rotation_scope_and_redaction(capsys):
    from unittest.mock import MagicMock
    import runpy
    from psycopg import sql
    script=Path(__file__).resolve().parents[2]/'scripts/rotate_runtime.py'
    rotate=runpy.run_path(str(script))['rotate']
    old=secrets.token_hex(24)
    new=secrets.token_hex(24)
    stage=MagicMock(ROLE='mm_stage_runtime',sql=sql)
    for rejected in (old,'short',new+' '):
        with pytest.raises(ValueError):
            rotate(stage,None,old,rejected)
    stage.connect.assert_not_called()
    db=stage.connect.return_value.__enter__.return_value
    db.pgconn.encrypt_password.return_value=b'SCRAM-SHA-256$fixture'
    rotate(stage,None,old,new)
    db.commit.assert_called_once()
    stage.boundary.assert_called_once_with(db,'mm_stage_runtime')
    statements=[str(c.args[0]) for c in db.execute.call_args_list]
    assert len(statements)==2 and 'ALTER ROLE mm_stage_runtime PASSWORD' in statements[0]
    assert "usename='mm_stage_runtime'" in statements[1]
    assert [call.args[0] for call in stage.connect.call_args_list]==['mm_stage_runtime','mm_stage_runtime']
    output=capsys.readouterr().out
    assert 'fixture' not in output
    assert all(value not in output+str(statements) for value in (old,new))


def test_private_launcher_masks_and_pipes(monkeypatch, capsys):
    import runpy
    from unittest.mock import MagicMock
    import subprocess
    import sys
    from types import SimpleNamespace

    module=runpy.run_path(str(Path(__file__).resolve().parents[2]/'scripts/stage_wsl.py'))
    secret=secrets.token_hex(20)
    dialog=MagicMock()
    dialog.askstring.return_value=secret
    monkeypatch.setitem(sys.modules,'tkinter',SimpleNamespace(simpledialog=dialog))
    worker=MagicMock()
    monkeypatch.setattr(subprocess,'check_output',lambda *a,**k:'/test/launcher.py')
    monkeypatch.setattr(subprocess,'Popen',worker)
    with pytest.raises(SystemExit) as stopped:
        module['start_private']()
    assert dialog.askstring.call_args.kwargs['show']=='*'
    assert secret not in str(worker.call_args)
    assert worker.call_args.kwargs==dict(stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
    worker.return_value.__enter__.return_value.stdin.write.assert_called_once_with(secret.encode()+b'\n')
    assert secret not in str(stopped.value)+str(capsys.readouterr())
    worker.reset_mock()
    dialog.askstring.return_value=None
    with pytest.raises(SystemExit):
        module['start_private']()
    worker.assert_not_called()


def test_runtime_login_parity_without_network(monkeypatch, capsys):
    """Compare the earlier direct login and the self-rotation driver arguments."""
    import runpy
    import supabase_stage as stage
    script=Path(__file__).resolve().parents[2]/'scripts/rotate_runtime.py'
    rotate=runpy.run_path(str(script))['rotate']
    calls=[]
    def intercept(**kwargs):
        calls.append(kwargs)
        raise stage.psycopg.OperationalError('synthetic connection stop')
    monkeypatch.setattr(stage.psycopg,'connect',intercept)
    ca=Path('fixture-ca.crt')
    for old in [secrets.token_hex(20), ' '+secrets.token_hex(16)+' ', 'x$@&!#%'+chr(233)]:
        calls.clear()
        with pytest.raises(stage.psycopg.OperationalError):
            stage.connect(stage.ROLE,old,ca)
        with pytest.raises(stage.psycopg.OperationalError):
            rotate(stage,ca,old,secrets.token_hex(20))
        assert len(calls)==2 and calls[0]==calls[1]
        assert calls[1]['password']==old
        assert calls[1]['user']=='mm_stage_runtime.'+stage.REF
        assert calls[1]['host']==stage.HOST and calls[1]['port']==5432
        assert calls[1]['sslmode']=='verify-full' and calls[1]['sslrootcert']==str(ca)
        assert old not in capsys.readouterr().out
