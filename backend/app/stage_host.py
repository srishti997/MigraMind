"""Single-operator staging over a private SSH tunnel and mandatory client TLS."""
import asyncio
from collections import deque
import getpass
import os
from pathlib import Path
import secrets
import ssl
import sys
import time
import warnings

import uvicorn
from starlette.responses import Response
from .personal_stage import config, create_app, require
from .stage_policy import HOST, ROLE, REF, designated

HOSTNAME = 'stage.localhost'
ORIGIN = 'https://' + HOSTNAME


class Tunnel:
    """Internal adapter only. Transport authentication belongs to the TLS listener."""
    def __init__(self, app, key):
        self.app = app
        self.key = key.encode('ascii')
        self.hits = deque()

    async def __call__(self, scope, receive, send):
        headers = scope.get('headers', [])
        if (scope['type'] != 'http' or scope.get('scheme') != 'https'
                or (scope.get('client') or (None,))[0] != '127.0.0.1'
                or [v for k,v in headers if k.lower()==b'host'] != [HOSTNAME.encode()]
                or any(k.lower().startswith((b'forwarded', b'x-forwarded-', b'x-stage-', b'x-real-ip'))
                       for k,_ in headers)
                or sum(len(k)+len(v) for k,v in headers)>16384):
            return await Response(status_code=403)(scope,receive,send)
        now = time.monotonic()
        while self.hits and self.hits[0] <= now-60:
            self.hits.popleft()
        if len(self.hits)>=120:
            return await Response(status_code=429)(scope,receive,send)
        self.hits.append(now)
        # All requests share one conservative IP bucket across the SSH tunnel.
        trusted = [(b'x-stage-key',self.key),(b'x-stage-client',b'127.0.0.1')]
        async with asyncio.timeout(30):
            await self.app(dict(scope,headers=headers+trusted),receive,send)


def listener(app, directory):
    return uvicorn.Config(app,host='127.0.0.1',port=8443,workers=1,
        ssl_keyfile=str(directory/'server.key'),ssl_certfile=str(directory/'server.pem'),
        ssl_ca_certs=str(directory/'client-ca.pem'),ssl_cert_reqs=ssl.CERT_REQUIRED,
        proxy_headers=False,access_log=False,log_level='critical',server_header=False,
        http='h11',h11_max_incomplete_event_size=16384,limit_concurrency=16,
        timeout_keep_alive=5,ws='none',lifespan='off',interface='asgi3')


def main():
    require(sys.platform=='linux' and os.getuid()!=0 and sys.stdin.isatty())
    require(not any(k.startswith(('PG','STAGE_','UVICORN_')) or k in
                    ('DATABASE_URL','APP_ENV','WEB_CONCURRENCY') for k in os.environ))
    os.umask(0o077)
    home = Path.home()/'.migramind-stage'
    for path in (home,home/'server.key'):
        require(not path.is_symlink() and path.stat().st_uid==os.getuid()
                and not path.stat().st_mode & 0o077)
    mail = home/'mail'
    mail.mkdir(mode=0o700,exist_ok=True)
    require(not mail.is_symlink() and mail.stat().st_uid==os.getuid())
    key = secrets.token_hex(32)
    os.environ.update(APP_ENV='personal-staging', STAGE_ACK='private-fictional-only',
        STAGE_ORIGIN=ORIGIN, STAGE_PROXY_KEY=key, STAGE_DB_NAME='postgres',
        STAGE_DB_HOST=HOST, STAGE_DB_USER=ROLE+'.'+REF, STAGE_DB_CA=str(home/'pooler.crt'),
        STAGE_MAIL_DIR=str(mail), STAGE_MAIL_PUBLIC_KEY=str(home/'mail-public.pem'))
    require(designated(config(dict(os.environ,STAGE_DB_PASSWORD='check-only'))[2]))
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        os.environ['STAGE_DB_PASSWORD']=getpass.getpass('Restricted runtime password: ')
    try:
        service = create_app()
    finally:
        del os.environ['STAGE_DB_PASSWORD'], os.environ['STAGE_PROXY_KEY']
    uvicorn.Server(listener(Tunnel(service,key),home)).run()


if __name__=='__main__':
    try:
        main()
    except Exception:
        sys.exit('Staging stopped. Check private files, TLS, runtime identity and revision 010.')
