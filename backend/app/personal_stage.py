"""Independent private rehearsal. No app.main import, dotenv, public binding or automatic migrations."""
import ipaddress
import os
import re
import secrets
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import URL, create_engine, event, text
from sqlalchemy.orm import Session

from .auth import Authentication, now, owned, owned_row
from .models import (User, LoginSession, SharingConsent, Contact, CheckinRevision, DailyCheckin,
                     SupportFeedback, Episode, SupportPreferences, Wellness, EarlySymptom,
                     Profile, AttackSession)
from .security import SecuritySettings, PrivateBoundary
from .staging_auth import StagingAuth, TestMailbox

from .stage_policy import SCHEMA, ROLE, PATH, designated, scoped, safe_role

STATIC = Path(__file__).resolve().parents[2] / "frontend" / "personal-stage" / "dist"
DELETION = [CheckinRevision, DailyCheckin, SupportFeedback, Episode, SupportPreferences,
            Wellness, EarlySymptom, Profile, AttackSession, Contact]
TABLES = {"episode": Episode, "wellness": Wellness, "early": EarlySymptom}
READ = {"/api/auth/session", "/api/account", "/api/records"}
POST = {"/api/auth/" + path for path in ("login","logout","logout-all","activity","request","confirm")}
POST.add("/api/records")


def require(ok):
    if not ok:
        raise RuntimeError("Unsafe or incomplete personal staging configuration")


def config(env, migration=False):
    require(env.get("APP_ENV") == "personal-staging" and
            env.get("STAGE_ACK") == "private-fictional-only" and not env.get("DATABASE_URL"))
    require(not any(k.startswith("PG") for k in env))
    origin = env.get("STAGE_ORIGIN", "")
    require(re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+",origin))
    key = env.get("STAGE_PROXY_KEY","")
    if not migration:
        require(re.fullmatch("[a-f0-9]{64}",key))
    host = env.get("STAGE_DB_HOST","")
    require(re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+",host))
    name = env.get("STAGE_DB_NAME","")
    require(name in ("migramind_personal_staging","postgres"))
    role = "mm_stage_migrator" if migration else ROLE
    username = env.get("STAGE_DB_USER",role)
    require(re.fullmatch(role+r"(?:\.[a-z0-9]+)?",username))
    ca = Path(env.get("STAGE_DB_CA",""))
    require(ca.is_absolute() and ca.is_file() and env.get("STAGE_DB_PASSWORD"))
    url = URL.create("postgresql+psycopg",username=username,password=env["STAGE_DB_PASSWORD"],
                     host=host,port=5432,database=name,
                     query={"sslmode":"verify-full","sslrootcert":str(ca),
                            "connect_timeout":"8","gssencmode":"disable"})
    return origin,key,url


def verify(conn, allow_public_temp=False):
    require(safe_role(conn.connection.driver_connection, ROLE, allow_public_temp))
    ok = conn.scalar(text("""
        SELECT current_user='mm_stage_runtime' AND session_user=current_user
          AND current_setting('search_path')='pg_catalog, migramind_stage, pg_temp'
          AND has_schema_privilege('migramind_stage','USAGE')
          AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
          AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid)
          AND NOT has_database_privilege(current_database(),'CREATE')
          AND NOT EXISTS (SELECT FROM pg_namespace WHERE has_schema_privilege(oid,'CREATE'))
          AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='migramind_stage'::regnamespace
              AND relkind='r' AND (relrowsecurity OR relforcerowsecurity
              OR pg_get_userbyid(relowner)<>'mm_stage_migrator'
              OR has_table_privilege(oid,'TRUNCATE,TRIGGER,REFERENCES')))
          AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='migramind_stage'::regnamespace
              AND relkind='r' AND relname NOT IN ('users','login_sessions','episodes','wellness',
              'early_symptoms','stage_codes','stage_limits') AND has_table_privilege(oid,'INSERT,UPDATE'))
          AND NOT has_table_privilege('migramind_stage.stage_identity','UPDATE,DELETE,INSERT')
          AND NOT has_table_privilege('migramind_stage.alembic_version','UPDATE,DELETE,INSERT')
          AND (SELECT marker FROM migramind_stage.stage_identity)='fictional-personal-v1'
          AND (SELECT version_num FROM migramind_stage.alembic_version)='010'
          AND EXISTS (SELECT FROM pg_constraint WHERE conrelid='migramind_stage.users'::regclass
                      AND conname='fictional_only' AND convalidated)
        FROM pg_roles r WHERE rolname=current_user"""))
    require(ok)


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["episode","wellness","early"]
    variant: Literal["A","B"]


def apply_preset(row, variant):
    if isinstance(row,Episode):
        row.trigger = "Unknown"
        row.severity = 3 if variant=="A" else 5
        row.notes = "Fictional "+variant
    elif isinstance(row,Wellness):
        row.stress = 2 if variant=="A" else 4
    else:
        row.symptom = "Fictional "+variant


def records(app,db,user):
    @app.get("/api/records")
    def list_records(s=Depends(db), account=Depends(user)):
        result=[]
        for kind,model in TABLES.items():
            for row in owned(s,model,account).order_by(model.id).all():
                if kind=="wellness":
                    variant="A" if row.stress==2 else "B"
                else:
                    variant="A" if (row.notes if kind=="episode" else row.symptom)=="Fictional A" else "B"
                result.append(dict(id=row.id,kind=kind,variant=variant,
                                   date=row.onset_at[:10] if kind=="early" else row.date))
        return result

    @app.post("/api/records",status_code=201)
    def create(data:Record,s=Depends(db),account=Depends(user)):
        model=TABLES[data.kind]
        if owned(s,model,account).count()>=50:
            raise HTTPException(429,"Fixture limit reached")
        stamp=now().isoformat()
        if model is Episode:
            row=Episode(date=stamp[:10])
        elif model is Wellness:
            if owned(s,model,account).filter_by(date=stamp[:10]).first():
                raise HTTPException(409,"Update today's existing wellness fixture")
            row=Wellness(date=stamp[:10],timezone_name="UTC",recorded_at=stamp)
        else:
            row=EarlySymptom(onset_at=stamp,recorded_at=stamp,timezone_name="UTC")
        row.owner_id=account.id
        apply_preset(row,data.variant)
        s.add(row)
        s.flush()
        result={"id":row.id}
        s.commit()
        return result

    @app.put("/api/records/{kind}/{record_id}",status_code=204)
    def edit(kind:str,record_id:int,data:Record,s=Depends(db),account=Depends(user)):
        if kind!=data.kind:
            raise HTTPException(422,"Preset mismatch")
        apply_preset(owned_row(s,TABLES[kind],record_id,account),data.variant)
        s.commit()

    @app.delete("/api/records/{kind}/{record_id}",status_code=204)
    def remove(kind:str,record_id:int,s=Depends(db),account=Depends(user)):
        s.delete(owned_row(s,TABLES[kind],record_id,account))
        s.commit()


def application(engine,origin,key,delivery,static=STATIC, *, allow_public_temp=False):
    engine=scoped(engine)
    with engine.connect() as conn:
        verify(conn, allow_public_temp)
    host=origin.removeprefix("https://")
    settings=SecuritySettings(True,(origin,),(host,),4,"",False,True)
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

    def db():
        with Session(engine) as s:
            yield s

    policy=StagingAuth(delivery)
    auth=Authentication(app,db,User,LoginSession,SharingConsent,Contact,DELETION,
                        settings=settings,staging=policy)
    records(app,db,auth.require_user)

    @app.exception_handler(RequestValidationError)
    async def invalid(request,error):
        return JSONResponse({"detail":"Invalid fictional input"},422)

    @app.middleware("http")
    async def gate(request:Request,call_next):
        def reject(status=403):
            return JSONResponse({"detail":"Staging request denied"},status)
        h=request.headers
        supplied=h.getlist("x-stage-key")
        if (not request.client or request.client.host!="127.0.0.1" or h.getlist("host")!=[host]
                or len(supplied)!=1 or not secrets.compare_digest(supplied[0].encode(),key.encode())
                or len(h.getlist("x-stage-client"))!=1 or len(h.getlist("x-csrf-token"))>1
                or request.scope["query_string"]):
            return reject()
        try:
            client=str(ipaddress.ip_address(h["x-stage-client"]))
        except (KeyError,ValueError):
            return reject()
        request.scope["client"]=(client,0)
        method,path=request.method,request.scope["path"]
        if path.startswith("/api"):
            item=re.fullmatch(r"/api/records/(episode|wellness|early)/[1-9][0-9]{0,8}",path)
            if not ((method=="GET" and path in READ) or (method=="POST" and path in POST)
                    or (method in ("PUT","DELETE") and item)
                    or (method=="DELETE" and path=="/api/account")):
                return reject()
            if method!="GET":
                if h.getlist("origin")!=[origin] or h.getlist("content-type")!=["application/json"]:
                    return reject()
                buf=bytearray()
                async for chunk in request.stream():
                    if len(buf)+len(chunk)>2048:
                        return reject(413)
                    buf.extend(chunk)
                request._body=bytes(buf)
        elif method!="GET" or not (path=="/" or path=="/index.html" or
                re.fullmatch(r"/assets/[\w-]+\.(js|css)",path)):
            return reject()
        response=await call_next(request)
        response.headers["Permissions-Policy"]="geolocation=(), camera=(), microphone=(), web-share=()"
        response.headers["Content-Security-Policy"]=("default-src 'self'; connect-src 'self'; "
            "base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'")
        return response

    app.mount("/",StaticFiles(directory=static,html=True))
    app.add_middleware(PrivateBoundary,production=True)
    return app


def create_app():
    origin,key,url=config(os.environ)
    require("personal-stage-v1" in (STATIC/"index.html").read_text())
    delivery=TestMailbox(os.environ["STAGE_MAIL_DIR"],os.environ["STAGE_MAIL_PUBLIC_KEY"])
    require(not delivery.directory.is_relative_to(STATIC.resolve()))
    exception=designated(url)
    engine=create_engine(url,pool_size=4,max_overflow=0,pool_timeout=5,
                         pool_pre_ping=True,hide_parameters=True,connect_args={"prepare_threshold":None})

    guard_pool(engine,url,exception)
    return application(engine,origin,key,delivery,allow_public_temp=exception)


def guard_pool(engine,url,exception):
    @event.listens_for(engine,"checkout")
    def secure(db,record,proxy):
        require(db.pgconn.ssl_in_use and db.info.host==url.host and db.info.dbname==url.database)
        with db.cursor() as cursor:
            require(db.info.user == url.username and db.info.port == url.port)
            cursor.execute("SHOW search_path")
            require(cursor.fetchone() == (PATH,))
            cursor.execute("SELECT current_database(), current_user, session_user, pg_my_temp_schema()")
            require(cursor.fetchone()==(url.database,ROLE,ROLE,0))
            cursor.execute("SET statement_timeout='12s'")
            cursor.execute("SET lock_timeout='4s'")
            require(safe_role(db, ROLE, exception))
        db.commit()
