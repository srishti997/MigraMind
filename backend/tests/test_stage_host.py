"""Loopback only. Real client certificate handshake, fictional app, no database."""
import importlib.util
from pathlib import Path
import secrets
import socket
import ssl
import threading
import time

from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.serialization import pkcs12
import pytest
import uvicorn
from starlette.responses import Response
from app.stage_host import HOSTNAME, Tunnel, listener


def test_private_listener(tmp_path):
    spec=importlib.util.spec_from_file_location('identity',Path(__file__).resolve().parents[2]/'scripts/stage_identity.py')
    identity=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(identity)
    directory=tmp_path/'fixture'
    password=secrets.token_bytes(32).hex().encode()
    identity.generate(directory,password)
    from app.staging_auth import TestMailbox
    mailbox=directory/'mail'
    mailbox.mkdir(mode=0o700)
    # Windows lacks POSIX mode bits. Directory validation has separate tests.
    delivery=TestMailbox.__new__(TestMailbox)
    delivery.directory=mailbox
    delivery.key=ser.load_pem_public_key((directory/'host/mail-public.pem').read_bytes())
    values=['tester-01@example.test','verify',secrets.token_urlsafe(32)]
    delivery(*values)
    assert identity.read_mail(directory,next(mailbox.glob('*.mail')),password)==values
    key,cert,_=pkcs12.load_key_and_certificates((directory/'operator.p12').read_bytes(),password)
    (directory/'test.pem').write_bytes(cert.public_bytes(ser.Encoding.PEM)+key.private_bytes(
        ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
    secret=secrets.token_hex(32)
    seen=[]

    async def fake(scope, receive, send):
        seen.append(dict(scope['headers']))
        response=Response('ok')
        response.set_cookie('one','a',secure=True)
        response.set_cookie('two','b',secure=True)
        await response(scope,receive,send)

    config=listener(Tunnel(fake,secret),directory/'host')
    assert not config.proxy_headers and config.host=='127.0.0.1'
    server=uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        address=sock.getsockname()
        worker=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
        worker.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(.025)
            assert server.started
            ctx=ssl.create_default_context(cafile=str(directory/'server-ca.pem'))

            def fetch(host=HOSTNAME,extra=''):
                with socket.create_connection(address,timeout=3) as raw:
                    with ctx.wrap_socket(raw,server_hostname=HOSTNAME) as tls:
                        tls.sendall(f'GET / HTTP/1.1\r\nHost: {host}\r\n{extra}Connection: close\r\n\r\n'.encode())
                        return tls.makefile('rb').read()

            try:
                assert not fetch()
            except (ssl.SSLError,ConnectionError):
                pass
            assert not seen
            ctx.load_cert_chain(str(directory/'test.pem'))
            assert b'403' in fetch('wrong.invalid')
            for name in ('X-Stage-Key','X-Stage-Client','X-Forwarded-Proto','Forwarded','X-Real-IP'):
                assert b'403' in fetch(extra=name+': spoof\r\n')
            assert not seen
            result=fetch(extra='Cookie: fictional=1\r\nX-CSRF-Token: fixture\r\n')
            assert b'200 OK' in result and result.lower().count(b'set-cookie:')==2
            assert seen[0][b'x-stage-key']==secret.encode() and secret.encode() not in result
            assert seen[0][b'x-stage-client']==b'127.0.0.1'
            assert seen[0][b'cookie']==b'fictional=1' and seen[0][b'x-csrf-token']==b'fixture'
        finally:
            server.should_exit=True
            worker.join(5)

def test_mailbox_diagnostics(tmp_path):
    from app.staging_auth import TestMailbox
    from cryptography.hazmat.primitives.asymmetric import rsa
    spec=importlib.util.spec_from_file_location('identity',Path(__file__).resolve().parents[2]/'scripts/stage_identity.py')
    identity=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(identity)
    host=tmp_path/'host'
    host.mkdir()
    mailbox=host/'mail'
    mailbox.mkdir(mode=0o700)
    password=('  '+secrets.token_hex(20)+'  ').encode()
    key=rsa.generate_private_key(65537,3072)
    private=tmp_path/'mail-private.pem'
    def save(k):
        private.write_bytes(k.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,
                                            ser.BestAvailableEncryption(password)))
    save(key)
    public=key.public_key().public_bytes(ser.Encoding.PEM,ser.PublicFormat.SubjectPublicKeyInfo)
    (host/'mail-public.pem').write_bytes(public)
    delivery=TestMailbox.__new__(TestMailbox)
    delivery.directory=mailbox
    delivery.key=key.public_key()
    def read():
        return identity.read_mail(tmp_path,path,password,check_host=True)
    for purpose in ('verify','reset'):
        code=secrets.token_urlsafe(32)
        delivery('tester-09@example.test',purpose,code)
        path=next(mailbox.glob('*.mail'))
        if read()!=['tester-09@example.test',purpose,code]:
            pytest.fail('Mailbox round trip failed')
        path.unlink()
    with pytest.raises(identity.MailError,match='missing'):
        read()
    delivery('tester-09@example.test','verify',code)
    path=next(mailbox.glob('*.mail'))
    with pytest.raises(identity.MailError,match='unlock failed'):
        identity.read_mail(tmp_path,path,password.strip())
    with pytest.raises(identity.MailError,match='control character'):
        identity.read_mail(tmp_path,path,bytes([22]))
    path.write_bytes(bytes(384))
    with pytest.raises(identity.MailError,match='decryption failed'):
        read()
    path.write_bytes(bytes(383))
    with pytest.raises(identity.MailError,match='length'):
        read()
    path.unlink()
    delivery('tester-09@example.test','verify','invalid')
    path=next(mailbox.glob('*.mail'))
    with pytest.raises(identity.MailError,match='format is invalid'):
        read()
    save(rsa.generate_private_key(65537,3072))
    with pytest.raises(identity.MailError,match='does not match'):
        read()
    private.unlink()
    with pytest.raises(identity.MailError,match='private key missing'):
        read()
