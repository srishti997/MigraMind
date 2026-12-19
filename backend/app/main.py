from datetime import date, datetime, timezone
from typing import Literal
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from .assistance_defaults import DEFAULT_HELP_MESSAGE
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .security import SecuritySettings, PrivateBoundary
from .auth import Authentication, DisplayName, owned, owned_row
from .deployment import database_ready, DemoBoundary, operation_event
from pydantic import BaseModel, Field, ConfigDict, field_validator
from .phone import dialable_phone
from sqlalchemy import create_engine, event, String, Integer, BigInteger, Text, CheckConstraint, JSON, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

load_dotenv()
security = SecuritySettings.load()
url = security.database_url
engine = create_engine(url, connect_args={'check_same_thread': False} if url.startswith('sqlite') else {'connect_timeout':5},
    **({} if url.startswith('sqlite') else {'pool_timeout':5, 'pool_pre_ping':True}), echo=False, hide_parameters=True)
if url.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def enforce_sqlite_foreign_keys(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
SessionLocal = sessionmaker(bind=engine)
# Compatibility re-exports preserve existing route and prototype imports.
from .models import (Base, Owned, DemoDeployment, User, LoginSession, DailyCheckin,
    CheckinRevision, SharingConsent, Episode, Wellness, EarlySymptom, Contact,
    Profile, AttackSession, SupportPreferences, SupportFeedback, collection_models)
from .tracking_schemas import EpisodeIn, episode_values
class ContactIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    relationship: str = Field(max_length=100)
    phone: str = Field(min_length=1, max_length=32)
    @field_validator('phone')
    @classmethod
    def phone_syntax(cls,value):
        dialable_phone(value)
        return value
class ProfileIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name: DisplayName
    support: str = Field(max_length=3000)
    avoid: str = Field(max_length=3000)
    communication: str = Field(default='', max_length=3000)
    environment: str = Field(default='', max_length=2000)
def db():
    with SessionLocal() as session: yield session
@asynccontextmanager
async def lifespan(application):
    if security.synthetic_demo and not database_ready(engine, True):
        operation_event('startup_blocked')
        raise RuntimeError('Synthetic demonstration database is not initialized at the required schema')
    operation_event('startup_ready')
    yield

app = FastAPI(title='MigraMind API', description='Account-isolated local prototype. Not production hardened. No emergency dispatch.', lifespan=lifespan,
    docs_url=None if security.production else '/docs', redoc_url=None if security.production else '/redoc',
    openapi_url=None if security.production else '/openapi.json')
app.state.synthetic_demo = security.synthetic_demo
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
@app.exception_handler(RequestValidationError)
async def private_validation_errors(request, error):
    # Do not echo passwords, health fields, or raw validation inputs.
    return JSONResponse(status_code=422, content={'detail':[
        {'loc':[item['loc'][0]], 'msg':'Invalid or unexpected value', 'type':item['type']} for item in error.errors()]})
@app.exception_handler(SQLAlchemyError)
async def private_database_errors(request, error):
    # SQL exceptions may contain bound health values: never print their text.
    return JSONResponse(status_code=503, content={'detail':'The database could not complete this request. Try again.'})
app.add_middleware(CORSMiddleware, allow_origins=list(security.origins), allow_methods=['GET','POST','PUT','DELETE'], allow_headers=['Content-Type','X-CSRF-Token'], allow_credentials=True)
app.add_middleware(DemoBoundary, enabled=security.synthetic_demo, probe=lambda: database_ready(engine, True))
app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(security.hosts), www_redirect=False)
# Account deletion: feedback/episodes before referenced sessions; preferences before contacts.
auth = Authentication(app, db, User, LoginSession, SharingConsent, Contact,
    [CheckinRevision, DailyCheckin, SupportFeedback, Episode, SupportPreferences, Wellness, EarlySymptom, Profile, AttackSession, Contact], settings=security)
require_user = auth.require_user
@app.get('/api/health')
def health(): return {'status':'ok'}
@app.get('/api/ready')
def ready():
    available = database_ready(engine, security.synthetic_demo)
    if not available:
        operation_event('readiness_unavailable')
    return JSONResponse({'status': 'ready' if available else 'unavailable'}, status_code=200 if available else 503)
@app.get('/api/episodes')
def episodes(s: Session = Depends(db), user=Depends(require_user)): return owned(s,Episode,user).order_by(Episode.date.desc(), Episode.id.desc()).all()
@app.post('/api/episodes', status_code=201)
def add_episode(data: EpisodeIn, s: Session = Depends(db), user=Depends(require_user)):
    values = episode_values(data)
    if data.attack_session_id is not None and not owned(s,AttackSession,user).filter_by(id=data.attack_session_id).first(): raise HTTPException(422, 'Attack session not found')
    row = Episode(owner_id=user.id,**values); s.add(row); s.commit(); s.refresh(row); return row
@app.put('/api/episodes/{id}')
def edit_episode(id: int, data: EpisodeIn, s: Session = Depends(db), user=Depends(require_user)):
    row = owned_row(s,Episode,id,user)
    if not row: raise HTTPException(404, 'Episode not found')
    if data.attack_session_id is not None and not owned(s,AttackSession,user).filter_by(id=data.attack_session_id).first(): raise HTTPException(422, 'Attack session not found')
    for k,v in episode_values(data).items(): setattr(row,k,v)
    s.commit(); s.refresh(row); return row
@app.delete('/api/episodes/{id}', status_code=204)
def delete_episode(id: int, s: Session = Depends(db), user=Depends(require_user)):
    row=owned_row(s,Episode,id,user)
    if not row: raise HTTPException(404,'Episode not found')
    s.delete(row); s.commit()
@app.get('/api/contacts')
def contacts(s: Session = Depends(db), user=Depends(require_user)): return owned(s,Contact,user).all()
@app.post('/api/contacts', status_code=201)
def add_contact(data: ContactIn, s: Session = Depends(db), user=Depends(require_user)):
    row=Contact(owner_id=user.id,**data.model_dump()); s.add(row); s.commit(); s.refresh(row); return row
@app.put('/api/contacts/{id}')
def edit_contact(id: int, data: ContactIn, s: Session = Depends(db), user=Depends(require_user)):
    row=owned_row(s,Contact,id,user)
    if not row: raise HTTPException(404,'Contact not found')
    for k,v in data.model_dump().items(): setattr(row,k,v)
    s.commit(); s.refresh(row); return row
@app.delete('/api/contacts/{id}', status_code=204)
def delete_contact(id: int, s: Session = Depends(db), user=Depends(require_user)):
    row=owned_row(s,Contact,id,user)
    if not row: raise HTTPException(404,'Contact not found')
    owned(s,SupportPreferences,user).filter_by(preferred_contact_id=id).update({'preferred_contact_id':None})
    owned(s,SharingConsent,user).filter_by(contact_id=id).update({'contact_id':None,'revoked_at':datetime.now(timezone.utc).isoformat()})
    s.delete(row); s.commit()
@app.get('/api/profile')
def profile(s: Session = Depends(db), user=Depends(require_user)):
    row=owned(s,Profile,user).first()
    if not row and security.synthetic_demo: raise HTTPException(503, 'Demonstration unavailable')
    # Reading a new account must not insert example preferences or freeze its initial name.
    if not row:
        return dict(id=None, name=user.display_name, support='', avoid='', communication='', environment='')
    return row
@app.put('/api/profile')
def save_profile(data: ProfileIn, s: Session = Depends(db), user=Depends(require_user)):
    row=owned(s,Profile,user).first()
    if not row: row=Profile(owner_id=user.id,name=user.display_name); s.add(row)
    for k,v in data.model_dump(exclude_unset=True).items(): setattr(row,k,v)
    s.commit(); s.refresh(row); return row


def session_out(row):
    return {'id': row.id, 'started_at': row.started_at, 'ended_at': row.ended_at} if row else None

@app.get('/api/attack-sessions/current')
def current_session(s: Session = Depends(db), user=Depends(require_user)):
    return session_out(owned(s,AttackSession,user).order_by(AttackSession.id.desc()).first())

@app.get('/api/attack-sessions')
def attack_sessions(s: Session = Depends(db), user=Depends(require_user)):
    return [session_out(row) for row in owned(s,AttackSession,user).order_by(AttackSession.id.desc()).all()]

@app.post('/api/attack-sessions/start')
def start_session(s: Session = Depends(db), user=Depends(require_user)):
    row = owned(s,AttackSession,user).filter_by(active_slot=1).first()
    if row: return session_out(row)
    row = AttackSession(owner_id=user.id,started_at=datetime.now(timezone.utc).isoformat(), active_slot=1)
    s.add(row)
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        row = owned(s,AttackSession,user).filter_by(active_slot=1).first()
        if not row: raise HTTPException(409, 'Session changed; retry starting your session')
    s.refresh(row)
    return session_out(row)

@app.post('/api/attack-sessions/{id}/end')
def end_session(id: int, s: Session = Depends(db), user=Depends(require_user)):
    row = owned_row(s,AttackSession,id,user)
    if not row: raise HTTPException(404, 'Attack session not found')
    # Conditional update keeps repeat requests from changing the end timestamp.
    owned(s,AttackSession,user).filter(AttackSession.id == id, AttackSession.ended_at.is_(None)).update(
        {'ended_at': datetime.now(timezone.utc).isoformat(), 'active_slot': None})
    s.commit(); s.refresh(row)
    return session_out(row)

from .tracking_routes import register_tracking
register_tracking(app, db, Episode, Wellness, EarlySymptom, Contact, Profile, AttackSession, SupportPreferences, SupportFeedback, require_user, SharingConsent)


from .forecasting import ForecastServiceV1, ForecastResponseV1
forecast_service = ForecastServiceV1()

@app.get('/api/v1/forecast', response_model=ForecastResponseV1)
def forecast_status(user=Depends(require_user)):
    # Daily reports do not establish complete surveillance or validated prospective outcomes.
    # No request can train, load, or activate an experimental model.
    from fastapi.responses import JSONResponse
    return JSONResponse(forecast_service.status().model_dump(),headers={'Cache-Control':'no-store'})

from .support_routes import register_support
register_support(app, db, Contact, AttackSession, SupportPreferences, SupportFeedback, require_user)


@app.middleware('http')
async def private_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response

from .prospective import register_collection
register_collection(app, db, DailyCheckin, CheckinRevision, Episode, Wellness, require_user, auth.limiter)
app.add_middleware(PrivateBoundary, production=security.production)
