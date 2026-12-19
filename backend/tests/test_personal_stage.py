import secrets
import pytest
from fastapi import HTTPException
from app.personal_stage import config
from app.staging_auth import Passwords, Challenge


def test_strict_stage_config(tmp_path):
    ca = tmp_path / "stub.pem"
    ca.touch()
    env = dict(APP_ENV="personal-staging", STAGE_ACK="private-fictional-only",
               STAGE_ORIGIN="https://stage.example.test", STAGE_DB_HOST="db.example.test",
               STAGE_DB_NAME="postgres", STAGE_DB_PASSWORD=secrets.token_hex(),
               STAGE_PROXY_KEY=secrets.token_hex(32), STAGE_DB_CA=str(ca))
    _, _, url = config(env)
    assert url.query["sslmode"] == "verify-full" and url.query["sslrootcert"] == str(ca)
    for change in [dict(APP_ENV="production"),dict(STAGE_ACK=""),dict(DATABASE_URL="sqlite://"),
                   dict(PGSSLMODE="prefer"),dict(STAGE_ORIGIN="http://stage.example.test"),
                   dict(STAGE_DB_USER="postgres"),dict(STAGE_DB_USER="mm_stage_migrator"),
                   dict(STAGE_DB_HOST="localhost"),dict(STAGE_DB_CA=""),dict(STAGE_PROXY_KEY="")]:
        with pytest.raises(RuntimeError):
            config(env | change)


def test_bounded_hashing():
    p = Passwords()
    with p.capacity(), p.capacity(), pytest.raises(HTTPException) as caught:
        p.hash("fictional")
    assert caught.value.status_code == 429
    with p.capacity():
        pass


def test_no_unreserved_addresses():
    with pytest.raises(ValueError):
        Challenge(email="other@example.test", purpose="reset")


def test_encrypted_fictional_mail(tmp_path, monkeypatch):
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import hashes, serialization
    from pathlib import Path
    from types import SimpleNamespace
    from app.staging_auth import TestMailbox
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    public = tmp_path / "mail.pem"
    public.write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    directory = tmp_path / "mail"
    directory.mkdir(mode=0o700)
    # Windows lacks POSIX mode bits. Simulate both directory policies.
    stat = Path.stat
    with monkeypatch.context() as patch:
        mode = 0o40755
        patch.setattr(Path, "stat", lambda p, **kw: SimpleNamespace(st_mode=mode)
                      if p == directory else stat(p, **kw))
        with pytest.raises(RuntimeError):
            TestMailbox(directory, public)
        mode = 0o40700
        deliver = TestMailbox(directory, public)
    code = secrets.token_urlsafe(32)
    deliver("tester-80@example.test", "verify", code)
    blob = next(directory.glob("*.mail")).read_bytes()
    clear = key.decrypt(blob, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),
                                         algorithm=hashes.SHA256(), label=None))
    assert code.encode() not in blob and clear.endswith(code.encode())
