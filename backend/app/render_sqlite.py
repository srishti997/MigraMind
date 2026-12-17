"""Single-process, disposable Render entry point for the fictional demo only."""
import os
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, text
from starlette.requests import Headers
from starlette.responses import JSONResponse

from .hosted_sandbox import create_sandbox_app


def create_app():
    origin = os.getenv("DEMO_ORIGIN", "")
    host = os.getenv("RENDER_EXTERNAL_HOSTNAME", "")
    key = os.getenv("DEMO_PROXY_KEY", "")
    if (os.getenv("DEMO_SQLITE_ENABLED") != "fictional-only"
            or not re.fullmatch(r"https://[a-z0-9-]+\.vercel\.app", origin)
            or not re.fullmatch(r"[a-z0-9-]+\.onrender\.com", host)
            or not re.fullmatch("[0-9a-f]{64}", key)
            or os.getenv("DATABASE_URL")):
        raise RuntimeError("Missing or unsafe fictional demo configuration")

    directory = TemporaryDirectory(prefix="migramind-synthetic-")
    db = Path(directory.name) / "sandbox-synthetic.sqlite"
    db.touch(mode=0o600, exist_ok=False)
    engine = create_engine(URL.create("sqlite", database=str(db)),
                           connect_args={"check_same_thread": False, "timeout": 5})

    def close():
        engine.dispose()
        directory.cleanup()

    try:
        config = Config()
        config.set_main_option("script_location", str(
            Path(__file__).resolve().parents[1] / "hosted_sandbox_migrations"))
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, "head")
            version = conn.scalar(text("SELECT version_num FROM hosted_sandbox_alembic_version"))
            if version != "sandbox_001" or conn.scalar(text("SELECT id FROM hosted_sandbox_quota")) != 1:
                raise RuntimeError("Unexpected sandbox migration")
        sandbox = create_sandbox_app(engine, origin=origin)
    except Exception:
        close()
        raise

    @asynccontextmanager
    async def lifespan(_app):
        try:
            yield
        finally:
            close()

    sandbox.router.lifespan_context = lifespan
    public_host = origin.removeprefix("https://").encode()

    async def gateway(scope, receive, send):
        if scope["type"] == "lifespan":
            return await sandbox(scope, receive, send)
        if scope["type"] != "http":
            return await send({"type": "websocket.close", "code": 1008})
        headers = Headers(scope=scope)
        if scope["path"] == "/healthz" and scope["method"] == "GET":
            return await JSONResponse({"ok": True})(scope, receive, send)
        keys = headers.getlist("x-demo-key")
        if (headers.getlist("host") != [host] or headers.getlist("origin") != [origin]
                or len(keys) != 1 or not secrets.compare_digest(keys[0].encode(), key.encode())
                or scope["query_string"] or not scope["path"].startswith("/sandbox/")):
            return await JSONResponse({"detail": "Forbidden"}, 403,
                                      headers={"Cache-Control": "no-store"})(scope, receive, send)

        # Only the authenticated HTTPS relay can assert the public origin.
        # Discard forwarding headers and the relay key before entering FastAPI.
        keep = {b"content-length", b"content-type", b"cookie", b"x-sandbox-csrf", b"origin"}
        clean = [(k, v) for k, v in scope["headers"] if k in keep]
        await sandbox(dict(scope, scheme="https", headers=[(b"host", public_host), *clean]),
                      receive, send)

    return gateway
