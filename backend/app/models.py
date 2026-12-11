"""Import-safe ORM declarations. No configuration, engine or application startup."""
from sqlalchemy import String, Integer, BigInteger, Text, CheckConstraint, JSON, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from .assistance_defaults import DEFAULT_HELP_MESSAGE

class Base(DeclarativeBase): pass
class DemoDeployment(Base):
    __tablename__ = 'demo_deployments'
    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_version: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[str] = mapped_column(String(40))
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[str] = mapped_column(String(40))
class LoginSession(Base):
    __tablename__ = 'login_sessions'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_token: Mapped[str] = mapped_column(String(100))
    expires_at: Mapped[str] = mapped_column(String(40), index=True)
    last_activity_at_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
class Owned:
    # NULL means preserved, unclaimed pre-authentication records.
    owner_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True, index=True)
from .prospective_models import collection_models
DailyCheckin, CheckinRevision = collection_models(Base, Owned)

class SharingConsent(Owned, Base):
    __tablename__ = 'sharing_consents'
    id: Mapped[int] = mapped_column(primary_key=True)
    contact_id: Mapped[int | None] = mapped_column(ForeignKey('contacts.id', ondelete='SET NULL'), nullable=True)
    scope: Mapped[str] = mapped_column(String(30))
    granted_at: Mapped[str] = mapped_column(String(40))
    revoked_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
class Episode(Owned, Base):
    __tablename__ = 'episodes'
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    severity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    trigger: Mapped[str] = mapped_column(String(100))
    notes: Mapped[str] = mapped_column(Text)
    started_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ended_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    timezone_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pain_location: Mapped[str] = mapped_column(String(200), default='')
    symptoms: Mapped[list] = mapped_column(JSON, default=list)
    functional_impact: Mapped[str] = mapped_column(String(100), default='')
    medications: Mapped[list] = mapped_column(JSON, default=list)
    attack_session_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
class Wellness(Owned, Base):
    __tablename__ = 'wellness'
    __table_args__ = (UniqueConstraint('owner_id', 'date', name='wellness_owner_date'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    timezone_name: Mapped[str] = mapped_column(String(100))
    recorded_at: Mapped[str] = mapped_column(String(40))
    sleep_hours: Mapped[float | None] = mapped_column(nullable=True)
    sleep_quality: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stress: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hydration_ml: Mapped[int | None] = mapped_column(Integer, nullable=True)
    missed_meals: Mapped[bool | None] = mapped_column(nullable=True)
    screen_hours: Mapped[float | None] = mapped_column(nullable=True)
    menstrual_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    episode_observation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    observation_recorded_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
class EarlySymptom(Owned, Base):
    __tablename__ = 'early_symptoms'
    id: Mapped[int] = mapped_column(primary_key=True)
    symptom: Mapped[str] = mapped_column(String(200))
    onset_at: Mapped[str] = mapped_column(String(40))
    timezone_name: Mapped[str] = mapped_column(String(100))
    recorded_at: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default='')
class Contact(Owned, Base):
    __tablename__ = 'contacts'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    relationship: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(32))
class Profile(Owned, Base):
    __tablename__ = 'profiles'
    __table_args__ = (UniqueConstraint('owner_id', name='profiles_owner'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), default='Alex')
    support: Mapped[str] = mapped_column(Text, default='Please keep the room quiet and dim. Ask before calling or visiting.')
    avoid: Mapped[str] = mapped_column(Text, default='Bright lights, strong fragrances, and loud sounds.')
    communication: Mapped[str] = mapped_column(Text, default='')
    environment: Mapped[str] = mapped_column(Text, default='')
class AttackSession(Owned, Base):
    __tablename__ = 'attack_sessions'
    __table_args__ = (CheckConstraint('(ended_at IS NULL AND active_slot = 1) OR (ended_at IS NOT NULL AND active_slot IS NULL)', name='session_state'), UniqueConstraint('owner_id','active_slot',name='session_owner_active'))
    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[str] = mapped_column(String(40))
    ended_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    active_slot: Mapped[int | None] = mapped_column(Integer, nullable=True)
class SupportPreferences(Owned, Base):
    __tablename__ = 'support_preferences'
    __table_args__ = (UniqueConstraint('owner_id', name='support_preferences_owner'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    preferred_contact_id: Mapped[int | None] = mapped_column(ForeignKey('contacts.id', ondelete='SET NULL'), nullable=True)
    communication_method: Mapped[str] = mapped_column(String(20), default='none')
    preferred_actions: Mapped[list] = mapped_column(JSON, default=list)
    large_text: Mapped[bool] = mapped_column(Boolean, default=False)
    reduce_motion: Mapped[bool] = mapped_column(Boolean, default=False)
    simplified_view: Mapped[bool] = mapped_column(Boolean, default=False)
    use_feedback: Mapped[bool] = mapped_column(Boolean, default=False)
    ranking_mode: Mapped[str] = mapped_column(String(20), default='adaptive')
    help_message: Mapped[str] = mapped_column(String(400), default=DEFAULT_HELP_MESSAGE)
    emergency_number: Mapped[str] = mapped_column(String(6), default='112')
class SupportFeedback(Owned, Base):
    __tablename__ = 'support_feedback'
    __table_args__ = (UniqueConstraint('session_id','action_id',name='one_rating_per_session_action'),
        CheckConstraint("action_id IN ('call_contact','prepare_sms','support_card')",name='nonemergency_feedback_action'))
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey('attack_sessions.id'))
    action_id: Mapped[str] = mapped_column(String(30))
    helpful: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[str] = mapped_column(String(40))
