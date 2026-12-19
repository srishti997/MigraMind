"""Fictional-only verification and reset. No SMTP, user-controlled URLs or token logs."""
from contextlib import contextmanager
from pathlib import Path
import re
import secrets
from threading import BoundedSemaphore
from typing import Literal

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from .auth import digest, hasher, now
from .models import LoginSession, User

IDENTITY = r"tester-[0-9]{2}@example\.test"
GENERIC = {"detail": "If eligible, a code will be available in the private test mailbox."}


class Challenge(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern="^" + IDENTITY + "$")
    purpose: Literal["verify", "reset"]


class Confirmation(Challenge):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$", repr=False)
    password: str = Field(min_length=15, max_length=128, repr=False)


class Passwords:
    # Each parallel Argon2id operation costs 64 MiB. Never queue unbounded work.
    slots = BoundedSemaphore(2)

    @contextmanager
    def capacity(self):
        if not self.slots.acquire(blocking=False):
            raise HTTPException(429, "Authentication busy", headers={"Retry-After": "5"})
        try:
            yield
        finally:
            self.slots.release()

    def hash(self, value):
        with self.capacity():
            return hasher.hash(value)

    def verify(self, encoded, value):
        with self.capacity():
            return hasher.verify(encoded, value)


class TestMailbox:
    """Only a tester holding the offline private key can read a delivery."""
    def __init__(self, directory, public_key):
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
        from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
        self.key = load_pem_public_key(Path(public_key).read_bytes())
        self.directory = Path(directory).resolve(strict=True)
        if (not isinstance(self.key, RSAPublicKey) or self.key.key_size < 3072 or
                not self.directory.is_dir() or self.directory.stat().st_mode & 0o077):
            raise RuntimeError("Private staging mailbox required")

    def __call__(self, address, purpose, code):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding
        ciphertext = self.key.encrypt(f"{address} {purpose} {code}".encode(),
            padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        with (self.directory / (secrets.token_hex(16) + ".mail")).open("xb") as out:
            out.write(ciphertext)


class StagingAuth:
    passwords = Passwords()

    def __init__(self, deliver):
        self.deliver = deliver

    @staticmethod
    def identity(email):
        if not re.fullmatch(IDENTITY, email):
            raise HTTPException(422, "Use a reserved tester address")

    def limit(self, s, request, email):
        # Separate, committed pre-auth budget; rollback of a bad password cannot refund it.
        buckets = [("global", 300), ("ip:" + request.client.host, 60)]
        if email:
            self.identity(email)
            buckets.append(("account:" + email, 15))
        for key, maximum in buckets:
            count = s.scalar(text("""
                INSERT INTO migramind_stage.stage_limits AS l (bucket, period, used)
                VALUES (:key, floor(extract(epoch FROM clock_timestamp())/900), 1)
                ON CONFLICT (bucket) DO UPDATE SET period=excluded.period,
                  used=CASE WHEN l.period=excluded.period THEN l.used+1 ELSE 1 END
                RETURNING used"""), {"key":digest(key)})
            if count > maximum:
                s.commit()
                raise HTTPException(429, "Too many attempts", headers={"Retry-After":"900"})
        s.commit()

    def register_routes(self, app, db, session, csrf):
        def check(s, request, data):
            row = session(request,s)
            csrf(request,row)
            if row.user_id is not None:
                raise HTTPException(409, "Sign out first")
            self.limit(s, request, data.email)
            # Serialize requests and confirmations, including absent users.
            s.execute(text("SELECT pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtext(:address))"), {"address":data.email})
            return s.query(User).filter_by(email=data.email).with_for_update().first()

        @app.post("/api/auth/request", status_code=202)
        def request_code(data:Challenge, request:Request, s=Depends(db)):
            user = check(s,request,data)
            code = secrets.token_urlsafe(32)
            eligible = (user is None) == (data.purpose == "verify")
            # Do the same DB and delivery work even for ineligible requests.
            # A decoy cannot become valid if account state changes later.
            s.execute(text("""
                INSERT INTO migramind_stage.stage_codes (address, purpose, fingerprint, expires, user_id)
                VALUES (:address, :purpose, :fingerprint, clock_timestamp()+interval '15 minutes', :uid)
                ON CONFLICT (address,purpose) DO UPDATE SET fingerprint=excluded.fingerprint,
                    expires=excluded.expires, user_id=excluded.user_id"""),
                dict(address=data.email, purpose=data.purpose, uid=user.id if user else None,
                     fingerprint=digest(code if eligible else secrets.token_urlsafe(32))))
            self.deliver(data.email,data.purpose,code)
            s.commit()
            return GENERIC

        @app.post("/api/auth/confirm",status_code=204)
        def confirm(data:Confirmation, request:Request, s=Depends(db)):
            user = check(s,request,data)
            consumed = s.execute(text("""
                DELETE FROM migramind_stage.stage_codes WHERE address=:address AND purpose=:purpose
                AND fingerprint=:fingerprint AND expires>clock_timestamp()
                RETURNING user_id"""), dict(address=data.email,purpose=data.purpose,
                                           fingerprint=digest(data.code))).first()
            if (not consumed or (data.purpose=="verify") != (user is None)
                    or consumed.user_id != (user.id if user else None)):
                raise HTTPException(400, "Invalid or expired code")
            password = self.passwords.hash(data.password)
            if user is None:
                s.add(User(email=data.email,display_name="Tester "+data.email[7:9],
                           password_hash=password,created_at=now().isoformat()))
            else:
                user.password_hash = password
                s.query(LoginSession).filter_by(user_id=user.id).delete(synchronize_session=False)
            s.execute(text("DELETE FROM migramind_stage.stage_codes WHERE address=:address"),dict(address=data.email))
            s.commit()
