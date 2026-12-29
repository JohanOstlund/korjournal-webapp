"""
Körjournal API v2 - Improved version with:
- Bcrypt password hashing
- Rate limiting
- Proper logging
- Lifespan management
- Configurable SSL verification
- Better security
"""
import os, json, asyncio, logging, math
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Optional, List
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, Depends, Query, Response, HTTPException, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import Double, and_, inspect, or_, text
from sqlalchemy.dialects import mysql
from pydantic import AfterValidator, BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .db import SessionLocal, engine, get_db
from .models import (
    Base, Trip, Vehicle, Place, OdometerSnapshot, TripTemplate, Setting,
    User, HASetting, APIToken
)
from .pdf import render_journal_pdf
from .security import sign_jwt, verify_jwt, hash_password, verify_password
from .security import verify_token as verify_pat, hash_token as hash_pat, gen_plain_api_token, is_expired

# ===== Logging Setup =====
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===== Configuration =====
ENV_HA_FORCE_DOMAIN = os.getenv("HA_FORCE_DOMAIN", "kia_uvo")
ENV_HA_FORCE_SERVICE = os.getenv("HA_FORCE_SERVICE", "force_update")
ENV_HA_FORCE_DATA = os.getenv("HA_FORCE_DATA")
HA_VERIFY_SSL = os.getenv("HA_VERIFY_SSL", "true").lower() == "true"

COOKIE_NAME = "session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax")
# Utan Max-Age blir sessionen en ren sessionscookie, som iOS slänger så fort
# PWA:n dödas — då möts man av inloggningsrutan varje gång en mätarställning
# ska knappas in. Livslängden följer JWT:ns, annars pekar cookien på en token
# som redan gått ut.
COOKIE_MAX_AGE = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")) * 60


def cookie_is_secure(request: Request) -> bool:
    """Secure-flaggan måste följa protokollet, inte en fast inställning.

    Sätts den alltid kastar webbläsaren cookien över LAN:ets http och ingen kan
    logga in hemma; sätts den aldrig går sessionen i klartext den dag någon når
    appen över http. nginx sätter X-Forwarded-Proto.
    """
    if COOKIE_SECURE:
        return True
    return request.headers.get("x-forwarded-proto", request.url.scheme) == "https"

# ===== Startup/Shutdown =====
def ensure_admin(db: Session):
    """Ensure admin user exists."""
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD", "admin1234")

    if not username or not password:
        logger.warning("ADMIN_USERNAME or ADMIN_PASSWORD not set. Skipping admin creation.")
        return

    if len(password) < 8:
        logger.error("ADMIN_PASSWORD must be at least 8 characters!")
        raise ValueError("ADMIN_PASSWORD too short")

    u = db.query(User).filter(User.username == username).first()
    if not u:
        logger.info(f"Creating admin user: {username}")
        u = User(username=username, password_hash=hash_password(password), is_admin=True)
        db.add(u)
        db.commit()
        logger.info("Admin user created successfully")
    else:
        if not u.is_admin:
            logger.info(f"Upgrading user '{username}' to admin")
            u.is_admin = True
            db.commit()
        logger.info(f"Admin user '{username}' already exists")

def warn_if_km_columns_not_upgraded():
    """create_all ändrar aldrig befintliga kolumner. Med FLOAT avrundas mätarställningarna."""
    try:
        if engine.dialect.name not in ("mysql", "mariadb"):
            return
        schema = inspect(engine)
        kvar = []
        for tabell in Base.metadata.sorted_tables:
            km = [k.name for k in tabell.columns if isinstance(k.type, Double)]
            if not km:
                continue
            typer = {k["name"]: k["type"] for k in schema.get_columns(tabell.name)}
            kvar += [f"{tabell.name}.{k}" for k in km if not isinstance(typer[k], mysql.DOUBLE)]
        if kvar:
            logger.warning(
                f"Databasen är inte uppgraderad, mätarställningar avrundas ({', '.join(kvar)}). "
                "Kör alembic upgrade head, se Uppgradera i README."
            )
    except Exception:
        # Kontrollen får aldrig hindra starten.
        logger.exception("Kunde inte kontrollera km-kolumnerna")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    # Startup
    logger.info("Starting up Körjournal API...")
    Base.metadata.create_all(bind=engine)
    warn_if_km_columns_not_upgraded()
    db = SessionLocal()
    try:
        ensure_admin(db)
    finally:
        db.close()
    logger.info("Startup complete")
    yield
    # Shutdown
    logger.info("Shutting down...")

# ===== FastAPI App =====
app = FastAPI(
    title="Körjournal API",
    description="API för körjournal med autentisering och per-user data",
    version="2.0.0",
    lifespan=lifespan
)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """422 utan det avvisade värdet: nan och ensamma surrogat går inte att skriva som JSON,
    och inklistrade hemligheter ska inte ekas tillbaka."""
    detail = [{k: fel[k] for k in ("type", "loc", "msg")} for fel in exc.errors()]
    return JSONResponse({"detail": detail}, status_code=422)

# CORS – wildcard ("*") fungerar inte med credentials, så default till localhost
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== Helper Functions =====
bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    creds: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> User:
    """
    Ordning:
    1) Authorization: Bearer <token> där <token> först testas som JWT; om ogiltig testas som PAT
    2) Cookie-baserad JWT (fallback)
    """
    # 1) Authorization header
    if creds and creds.scheme.lower() == "bearer":
        token = creds.credentials
        ok, payload = verify_jwt(token)
        if ok:
            username = payload.get("sub")
            u = db.query(User).filter(User.username == username).first()
            if not u:
                raise HTTPException(401, "User not found")
            return u
        # prova som PAT
        request.state.via_api_token = True
        pats = db.query(APIToken).filter(APIToken.revoked == False).all()
        for pat in pats:
            if verify_pat(token, pat.token_hash):
                if is_expired(pat.expires_at):
                    raise HTTPException(401, "API token expired")
                u = db.query(User).filter(User.id == pat.user_id).first()
                if not u:
                    raise HTTPException(401, "User not found")
                return u
        raise HTTPException(401, "Invalid Authorization token")

    # 2) Cookie
    cookie_token = request.cookies.get(COOKIE_NAME)
    if not cookie_token:
        raise HTTPException(401, "Not authenticated")
    ok, payload = verify_jwt(cookie_token)
    if not ok:
        raise HTTPException(401, "Invalid session")
    username = payload.get("sub")
    u = db.query(User).filter(User.username == username).first()
    if not u:
        raise HTTPException(401, "User not found")
    return u


def get_session_user(request: Request, user: User = Depends(get_current_user)) -> User:
    """Kräver en inloggad session: en API-token får inte hantera API-token."""
    if getattr(request.state, "via_api_token", False):
        raise HTTPException(403, "Logga in för att hantera API-token")
    return user

def get_admin_user(user: User = Depends(get_current_user)) -> User:
    """Dependency to verify admin privileges."""
    if not user.is_admin:
        raise HTTPException(403, "Admin privileges required")
    return user

def get_ha_config(db: Session, user: User):
    """Get per-user HA settings with ENV fallback."""
    h = db.query(HASetting).filter(HASetting.user_id == user.id).first()

    own_base = ((h.base_url if h else None) or "").rstrip("/")
    global_base = (os.getenv("HA_BASE_URL") or "").rstrip("/")
    base = own_base or global_base
    token = h.token if h else None
    if not token and base == global_base:
        token = (os.getenv("HA_TOKEN") or "").strip()
    entity = h.odometer_entity if h and h.odometer_entity else os.getenv("HA_ODOMETER_ENTITY")

    domain = h.force_domain if h and h.force_domain else ENV_HA_FORCE_DOMAIN
    service = h.force_service if h and h.force_service else ENV_HA_FORCE_SERVICE

    data_json = None
    raw = h.force_data_json if h and h.force_data_json else ENV_HA_FORCE_DATA
    if raw:
        try:
            data_json = json.loads(raw)
        except Exception:
            data_json = None
    return base, token, entity, domain, service, data_json

def ensure_ha_token_usable(token: str) -> None:
    """Token går i ett HTTP-huvud. Felet får aldrig innehålla token."""
    if not (token.isascii() and token.isprintable()):
        raise HTTPException(400, "HA-token innehåller otillåtna tecken (bara utskrivbar ASCII går)")

def serialize_force_data(data: dict) -> str:
    """force_data_json som den sparas. Typerna för indata når inte inuti en dict."""
    serialized = json.dumps(data, ensure_ascii=False)
    try:
        serialized.encode("utf-8")
    except UnicodeEncodeError:
        raise HTTPException(400, "force_data_json innehåller ogiltiga tecken")
    if len(serialized) > MAX_TEXT:
        raise HTTPException(400, f"force_data_json får vara högst {MAX_TEXT} tecken")
    try:
        SettingsOut(force_data_json=data).model_dump_json()  # GET /settings ska kunna lämna den
    except ValueError:
        raise HTTPException(400, "force_data_json är för djupt nästlad")
    return serialized

def ha_locked_vehicle(db: Session, user: User) -> Optional[str]:
    """Regnr som användarens HA-koppling gäller, eller None för alla fordon."""
    h = db.query(HASetting).filter(HASetting.user_id == user.id).first()
    return (h.vehicle_reg or None) if h else None


def ensure_ha_covers_vehicle(db: Session, user: User, vehicle_reg: Optional[str]) -> None:
    """Home Assistant är kopplat till en bil, inte till alla.

    Utan den här kontrollen svarar HA glatt med den kopplade bilens
    mätarställning även när frågan gäller en annan bil — och skriver alltså in
    fel bils siffra i journalen. Force-varianten hinner dessutom sova bort
    35 sekunder först. Säg nej direkt i stället.
    """
    locked = ha_locked_vehicle(db, user)
    if not locked or not vehicle_reg:
        return
    if locked.strip().upper() != vehicle_reg.strip().upper():
        raise HTTPException(
            409,
            f"Home Assistant är kopplat till {locked}, inte {vehicle_reg}. "
            f"Fyll i mätarställningen manuellt."
        )


def ensure_no_overlap(db: Session, user_id: int, vehicle_id: int, start: datetime, end: Optional[datetime], exclude_id: Optional[int] = None):
    """Ensure no overlapping trips for the same user/vehicle."""
    q = db.query(Trip).filter(Trip.user_id == user_id, Trip.vehicle_id == vehicle_id)
    if exclude_id:
        q = q.filter(Trip.id != exclude_id)
    if end is None:
        q = q.filter(Trip.ended_at.is_(None) | and_(Trip.started_at <= start, Trip.ended_at > start))
    else:
        q = q.filter(
            or_(
                and_(Trip.started_at <= start, Trip.ended_at > start),
                and_(Trip.started_at < end, Trip.ended_at >= end),
                and_(Trip.started_at >= start, Trip.ended_at <= end),
                and_(Trip.ended_at.is_(None), Trip.started_at <= end),
            )
        )
    if db.query(q.exists()).scalar():
        raise HTTPException(status_code=400, detail="Overlapping/active trip for the same vehicle")

def odo_delta_distance(start_odo: Optional[float], end_odo: Optional[float]) -> Optional[float]:
    """Calculate distance from odometer readings."""
    if start_odo is None or end_odo is None:
        return None
    return round(end_odo - start_odo, 1)

def validate_trip(started_at: datetime, ended_at: Optional[datetime],
                  start_odo: Optional[float], end_odo: Optional[float],
                  distance_km: Optional[float]):
    """Avvisa en resa med orimliga tider, mätarställningar eller sträcka."""
    if ended_at is not None and ended_at <= started_at:
        raise HTTPException(400, "Sluttiden måste vara efter starttiden")
    if start_odo is not None and end_odo is not None and end_odo < start_odo:
        raise HTTPException(
            400,
            f"Slutmätarställningen {end_odo:.10g} är lägre än startmätarställningen {start_odo:.10g}"
        )
    if distance_km is not None and distance_km < 0:
        raise HTTPException(400, "Sträckan kan inte vara negativ")
    # ===== Protected Router =====
protected = APIRouter(dependencies=[Depends(get_current_user)])
# ===== Gemensamma indatatyper =====
MAX_KM = 10_000_000
# Mätarställning, och mallens förvalda sträcka.
Km = Annotated[float, Field(ge=0, le=MAX_KM, allow_inf_nan=False)]
# En resas sträcka: negativ nekas av validate_trip med 400.
TripKm = Annotated[float, Field(le=MAX_KM, allow_inf_nan=False)]

def reject_nul(value: str) -> str:
    """PostgreSQL kan inte spara NUL-tecken i text."""
    if "\x00" in value:
        raise ValueError("Texten får inte innehålla NUL-tecken")
    return value

def input_text(max_length: int):
    """Strängtypen i alla indatamodeller, aldrig ren str: utan max_length
    släpper Pydantic igenom ensamma surrogat."""
    return Annotated[str, Field(max_length=max_length), AfterValidator(reject_nul)]

MAX_TEXT = 10_000
FreeText = input_text(MAX_TEXT)

def column_text(column):
    """Text som sparas i en kolumn med fast bredd får högst kolumnens längd."""
    return input_text(column.type.length)

RegNo = column_text(Vehicle.reg_no)
DriverName = column_text(Trip.driver_name)

# ===== Bearer Token =======

class CreateTokenIn(BaseModel):
    name: column_text(APIToken.name)
    scope: Optional[column_text(APIToken.scope)] = "full"
    expires_days: Optional[int] = Field(None, ge=1, le=36500)  # None = aldrig (rekommenderas ej)

class TokenOut(BaseModel):
    id: int
    name: str
    scope: str
    created_at: datetime
    expires_at: Optional[datetime]
    revoked: bool

    class Config:
        from_attributes = True


@protected.post("/auth/tokens", response_model=TokenOut)
def create_token(payload: CreateTokenIn, user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    from datetime import timedelta, datetime
    plain = gen_plain_api_token()
    hashed = hash_pat(plain)
    expires_at = datetime.utcnow() + timedelta(days=payload.expires_days) if payload.expires_days else None
    t = APIToken(
        user_id=user.id,
        name=payload.name,
        token_hash=hashed,
        scope=payload.scope or "full",
        expires_at=expires_at,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    # Viktigt: returnera plaintext-token bara en gång (i header) så den inte skrivs i loggar
    return JSONResponse(
        content=TokenOut.model_validate(t).model_dump(mode="json"),
        headers={"X-Plain-API-Token": plain}
    )

@protected.get("/auth/tokens", response_model=List[TokenOut])
def list_tokens(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tokens = db.query(APIToken).filter(APIToken.user_id == user.id).order_by(APIToken.created_at.desc()).all()
    return [TokenOut.model_validate(t) for t in tokens]

@protected.delete("/auth/tokens/{token_id}")
def revoke_token(token_id: int, user: User = Depends(get_session_user), db: Session = Depends(get_db)):
    t = db.query(APIToken).filter(APIToken.id == token_id, APIToken.user_id == user.id).first()
    if not t:
        raise HTTPException(404, "Token not found")
    t.revoked = True
    db.commit()
    return {"status": "revoked"}



# ===== Pydantic Models =====
def to_naive_utc(value: datetime) -> datetime:
    """Databasen sparar UTC utan tidszon. En tid utan tidszon antas redan vara UTC."""
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)

def input_to_naive_utc(value: datetime) -> datetime:
    """to_naive_utc för indata: en tid som hamnar utanför kalendern i UTC blir ett valideringsfel."""
    try:
        return to_naive_utc(value)
    except OverflowError:
        raise ValueError("Tidpunkten går inte att räkna om till UTC")

UtcDateTime = Annotated[datetime, AfterValidator(input_to_naive_utc)]

# Journalen är svensk: exportens datum, månad och år räknas i svensk tid (resdatum).
SWEDISH_TZ = ZoneInfo("Europe/Stockholm")

def to_swedish_time(value: datetime) -> datetime:
    """Tid ur databasen (UTC utan tidszon) till svensk tid."""
    try:
        return value.replace(tzinfo=timezone.utc).astimezone(SWEDISH_TZ)
    except OverflowError:  # sista timmen år 9999: svensk tid ligger efter kalenderns slut
        return value

def swedish_year_start(year: int) -> datetime:
    """Midnatt 1 januari svensk tid, uttryckt som databasen sparar tid."""
    midnight = datetime(year, 1, 1, tzinfo=SWEDISH_TZ)
    try:
        return to_naive_utc(midnight)
    except OverflowError:  # år 1: gränsen ligger före kalenderns början
        return datetime.min

class LoginIn(BaseModel):
    username: column_text(User.username)
    password: FreeText

class ChangePasswordIn(BaseModel):
    current_password: FreeText
    new_password: FreeText

class TripIn(BaseModel):
    vehicle_reg: RegNo
    started_at: UtcDateTime
    ended_at: Optional[UtcDateTime] = None
    start_odometer_km: Optional[Km] = None
    end_odometer_km: Optional[Km] = None
    distance_km: Optional[TripKm] = None
    purpose: Optional[FreeText] = None
    business: bool = True
    driver_name: Optional[DriverName] = None
    start_address: Optional[FreeText] = None
    end_address: Optional[FreeText] = None

class TripOut(BaseModel):
    id: int
    vehicle_reg: str
    started_at: datetime
    ended_at: Optional[datetime]
    distance_km: Optional[float]
    start_odometer_km: Optional[float]
    end_odometer_km: Optional[float]
    purpose: Optional[str]
    business: bool
    driver_name: Optional[str] = None
    start_address: Optional[str] = None
    end_address: Optional[str] = None

    class Config:
        from_attributes = True

class StartTripIn(BaseModel):
    vehicle_reg: RegNo
    started_at: Optional[UtcDateTime] = None
    start_odometer_km: Optional[Km] = None
    purpose: Optional[FreeText] = None
    business: bool = True
    driver_name: Optional[DriverName] = None
    start_address: Optional[FreeText] = None
    end_address: Optional[FreeText] = None

class FinishTripIn(BaseModel):
    vehicle_reg: Optional[RegNo] = None
    trip_id: Optional[int] = None
    ended_at: Optional[UtcDateTime] = None
    end_odometer_km: Optional[Km] = None
    distance_km: Optional[TripKm] = None
    purpose: Optional[FreeText] = None
    business: Optional[bool] = None
    driver_name: Optional[DriverName] = None
    end_address: Optional[FreeText] = None

class TemplateIn(BaseModel):
    name: column_text(TripTemplate.name)
    default_purpose: Optional[FreeText] = None
    business: bool = True
    default_distance_km: Optional[Km] = None
    default_vehicle_reg: Optional[column_text(TripTemplate.default_vehicle_reg)] = None
    default_driver_name: Optional[column_text(TripTemplate.default_driver_name)] = None
    default_start_address: Optional[FreeText] = None
    default_end_address: Optional[FreeText] = None

class TemplateOut(BaseModel):
    id: int
    name: str
    default_purpose: Optional[str]
    business: bool
    default_distance_km: Optional[float]
    default_vehicle_reg: Optional[str]
    default_driver_name: Optional[str]
    default_start_address: Optional[str]
    default_end_address: Optional[str]

    class Config:
        from_attributes = True

class HAPollIn(BaseModel):
    vehicle_reg: Optional[FreeText] = None
    entity_id: Optional[FreeText] = None
    at: Optional[datetime] = None

class SettingsOut(BaseModel):
    ha_base_url: Optional[str] = None
    ha_odometer_entity: Optional[str] = None
    ha_vehicle_reg: Optional[str] = None
    ha_token_set: bool = False
    force_domain: Optional[str] = None
    force_service: Optional[str] = None
    force_data_json: Optional[dict] = None

class SettingsIn(BaseModel):
    ha_base_url: Optional[FreeText] = None
    ha_odometer_entity: Optional[column_text(HASetting.odometer_entity)] = None
    ha_vehicle_reg: Optional[column_text(HASetting.vehicle_reg)] = None
    ha_token: Optional[FreeText] = None
    force_domain: Optional[column_text(HASetting.force_domain)] = None
    force_service: Optional[column_text(HASetting.force_service)] = None
    force_data_json: Optional[dict] = None

class UserOut(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True

class CreateUserIn(BaseModel):
    username: column_text(User.username)
    password: FreeText

# ===== Open Routes (No Auth) =====
@app.post("/auth/login")
@limiter.limit("5/minute")
async def login(request: Request, payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    """Login endpoint with rate limiting."""
    logger.info(f"Login attempt for user: {payload.username}")
    u = db.query(User).filter(User.username == payload.username).first()

    if not u or not verify_password(payload.password, u.password_hash):
        logger.warning(f"Failed login attempt for user: {payload.username}")
        raise HTTPException(401, "Fel användarnamn eller lösenord")

    token = sign_jwt({"sub": u.username})
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=cookie_is_secure(request),
        samesite=COOKIE_SAMESITE,
        max_age=COOKIE_MAX_AGE,
        path="/"
    )
    logger.info(f"Successful login for user: {payload.username}")
    return {"ok": True, "user": {"username": u.username}}
# valfritt
class LoginOut(BaseModel):
    ok: bool
    user: dict
    access_token: str  # JWT

@app.post("/auth/token", response_model=LoginOut)
@limiter.limit("5/minute")
async def login_token(request: Request, payload: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.username == payload.username).first()
    if not u or not verify_password(payload.password, u.password_hash):
        raise HTTPException(401, "Fel användarnamn eller lösenord")
    token = sign_jwt({"sub": u.username})
    return {"ok": True, "user": {"username": u.username}, "access_token": token}
@app.post("/auth/logout")
def logout(request: Request, response: Response):
    """Logout endpoint."""
    # Attributen måste matcha dem cookien sattes med, annars vägrar
    # webbläsaren radera den och man blir kvar inloggad.
    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        secure=cookie_is_secure(request),
        samesite=COOKIE_SAMESITE,
    )
    return {"ok": True}

@app.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    """Get current user info."""
    return {"username": user.username}

def ensure_password_fits(password: str) -> None:
    """bcrypt tar högst 72 byte."""
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(400, "Lösenordet får vara högst 72 byte (till exempel å, ä och ö tar två)")

@app.post("/auth/change-password")
def change_password(
    payload: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change password endpoint."""
    if not verify_password(payload.current_password, user.password_hash):
        logger.warning(f"Failed password change attempt for user: {user.username}")
        raise HTTPException(400, "Fel nuvarande lösenord")

    if not payload.new_password or len(payload.new_password) < 8:
        raise HTTPException(400, "Nytt lösenord måste vara minst 8 tecken")
    ensure_password_fits(payload.new_password)

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    logger.info(f"Password changed for user: {user.username}")
    return {"ok": True}

# ===== Admin User Management =====
@app.post("/admin/users", response_model=UserOut)
def create_user(
    payload: CreateUserIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin endpoint to create a new user."""
    if not payload.username or not payload.password:
        raise HTTPException(400, "Användarnamn och lösenord krävs")

    if len(payload.password) < 8:
        raise HTTPException(400, "Lösenord måste vara minst 8 tecken")
    ensure_password_fits(payload.password)

    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(400, "Användaren finns redan")

    new_user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        is_admin=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    logger.info(f"Admin {admin.username} created new user: {new_user.username}")
    return UserOut(id=new_user.id, username=new_user.username)

@app.get("/admin/users", response_model=List[UserOut])
def list_users(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin endpoint to list all users."""
    users = db.query(User).order_by(User.username).all()
    return [UserOut(id=u.id, username=u.username) for u in users]

@app.delete("/admin/users/{user_id}")
def delete_user(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Admin endpoint to delete a user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "Användare hittades inte")

    if user.is_admin:
        raise HTTPException(400, "Kan inte ta bort admin-användare")

    if user.id == admin.id:
        raise HTTPException(400, "Kan inte ta bort sig själv")

    db.delete(user)
    try:
        db.commit()
    except IntegrityError:
        # Det som hör till användaren pekar på raden; journalen raderas aldrig på köpet.
        db.rollback()
        raise HTTPException(409, "Användaren har resor, mallar, API-token eller inställningar och kan inte tas bort")
    logger.info(f"Admin {admin.username} deleted user: {user.username}")
    return {"status": "deleted"}

@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Health check endpoint."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse({"status": "db_error", "error": str(e)}, status_code=500)



# ----- Settings (per user) -----
@protected.get("/settings", response_model=SettingsOut)
def get_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user-specific HA settings."""
    h = db.query(HASetting).filter(HASetting.user_id == user.id).first()
    return SettingsOut(
        ha_base_url=h.base_url if h else None,
        ha_odometer_entity=h.odometer_entity if h else None,
        ha_vehicle_reg=h.vehicle_reg if h else None,
        ha_token_set=bool(h and h.token),
        force_domain=h.force_domain if h else None,
        force_service=h.force_service if h else None,
        force_data_json=json.loads(h.force_data_json) if h and h.force_data_json else None,
    )

@protected.put("/settings", response_model=SettingsOut)
def put_settings(payload: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update user-specific HA settings."""
    # Allt kontrolleras innan något ändras: ett avvisat anrop sparar ingenting.
    token = (payload.ha_token or "").strip()
    ensure_ha_token_usable(token)
    vehicle_reg = (payload.ha_vehicle_reg or "").strip().upper()
    max_reg = HASetting.vehicle_reg.type.length
    if len(vehicle_reg) > max_reg:  # versaler kan bli längre än det som skickades, t.ex. ß
        raise HTTPException(400, f"Regnr får vara högst {max_reg} tecken")
    force_data = serialize_force_data(payload.force_data_json) if payload.force_data_json else None

    h = db.query(HASetting).filter(HASetting.user_id == user.id).first()
    if not h:
        h = HASetting(user_id=user.id)
        db.add(h)
    if payload.ha_base_url is not None: h.base_url = payload.ha_base_url or None
    if payload.ha_odometer_entity is not None: h.odometer_entity = payload.ha_odometer_entity or None
    if payload.ha_vehicle_reg is not None: h.vehicle_reg = vehicle_reg or None
    if payload.force_domain is not None: h.force_domain = payload.force_domain or None
    if payload.force_service is not None: h.force_service = payload.force_service or None
    if payload.force_data_json is not None: h.force_data_json = force_data
    if token:
        h.token = token
    h.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(h)
    logger.info(f"Settings updated for user: {user.username}")
    return get_settings(user, db)

# ----- HA integration (per user) -----
async def ha_request(method: str, url: str, timeout: int, **kwargs) -> httpx.Response:
    """Anropa Home Assistant. Fel blir 502 eller 504: HA:s status och svar är inte API:ets egna."""
    try:
        async with httpx.AsyncClient(timeout=timeout, verify=HA_VERIFY_SSL) as client:
            r = await client.request(method, url, **kwargs)
    except httpx.TimeoutException:
        logger.error(f"HA timed out after {timeout}s")
        raise HTTPException(504, "Home Assistant svarade inte i tid")
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        logger.error(f"HA unreachable: {type(e).__name__}")
        raise HTTPException(502, "Det gick inte att nå Home Assistant")
    if r.status_code not in (200, 201):
        logger.error(f"HA request failed: {r.status_code} - {r.text}")
        raise HTTPException(502, f"Home Assistant svarade med status {r.status_code}")
    return r

@protected.post("/integrations/home-assistant/poll")
async def ha_poll(payload: HAPollIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Poll Home Assistant for odometer value."""
    ensure_ha_covers_vehicle(db, user, payload.vehicle_reg)
    base, token, entity, *_ = get_ha_config(db, user)
    if not (base and token and (entity or payload.entity_id)):
        raise HTTPException(400, "HA Base/Token/Entity not configured")
    ensure_ha_token_usable(token)
    eid = payload.entity_id or entity
    url = f"{base}/api/states/{eid}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    r = await ha_request("GET", url, timeout=10, headers=headers)
    try:
        value_km = float(r.json()["state"])
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        value_km = math.nan
    if not 0 <= value_km <= MAX_KM:  # även nan och oändligt
        logger.error(f"HA gave no odometer value: {r.text}")
        raise HTTPException(502, "Home Assistant gav ingen rimlig mätarställning")
    # En sensor kan ge många decimaler (76543.2109375); ingen mätare har mer än en.
    value_km = round(value_km, 1) + 0.0  # -0.0 blir 0.0
    at = datetime.utcnow()
    logger.info(f"HA poll successful for user {user.username}: {value_km} km")
    return {"status": "ok", "value_km": value_km, "entity": eid, "at": at.isoformat()}

@protected.post("/integrations/home-assistant/force-update-and-poll")
async def ha_force_update_and_poll(
    payload: HAPollIn,
    wait_seconds: int = Query(35, ge=0, le=120),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Force Home Assistant update then poll for odometer value."""
    ensure_ha_covers_vehicle(db, user, payload.vehicle_reg)
    base, token, entity, domain, service, data_json = get_ha_config(db, user)
    if not (base and token):
        raise HTTPException(400, "HA Base/Token not configured")
    ensure_ha_token_usable(token)
    svc_url = f"{base}/api/services/{domain}/{service}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Force-anropet blockerar tills HA:s coordinator svarat (kan ta >20s)
    await ha_request("POST", svc_url, timeout=60, headers=headers, json=data_json or {})

    logger.info(f"HA force update triggered for user {user.username}, waiting {wait_seconds}s...")
    await asyncio.sleep(wait_seconds)

    # kia_uvo:s force_update ber bara bilen ladda upp färsk data till molnet;
    # HA-sensorn uppdateras inte av det. Hämta molncachen med {domain}/update
    # innan avläsning så att entiteten speglar det nya värdet. Best effort -
    # misslyckas anropet returneras aktuellt sensorvärde som tidigare.
    refresh_url = f"{base}/api/services/{domain}/update"
    async with httpx.AsyncClient(timeout=60, verify=HA_VERIFY_SSL) as client:
        try:
            r = await client.post(refresh_url, headers=headers, json=data_json or {})
            if r.status_code not in (200, 201):
                logger.warning(f"HA cache refresh ({domain}/update) failed: {r.status_code} - {r.text}")
        except httpx.HTTPError as e:
            logger.warning(f"HA cache refresh ({domain}/update) failed: {e}")

    return await ha_poll(payload, user, db)

# ----- Trips -----
def backfill_previous_end_odometer(db: Session, user: User, veh: Vehicle, started_at: datetime, start_odo: Optional[float]) -> None:
    """Fyll i slutmätarställningen på förra resan med den här resans start.

    Volkswagens integration kan dröja en timme med att uppdatera mätaren, så
    Home Assistant avslutar resor utan slutvärde när sensorn inte hunnit ändras.
    Bilen står still mellan resorna, så nästa resas startvärde är förra resans
    slutvärde. Gäller bara senaste avslutade resan med samma bil, och bara om
    värdet inte är lägre än dess start.
    """
    if start_odo is None:
        return
    prev = (
        db.query(Trip)
        .filter(Trip.user_id == user.id, Trip.vehicle_id == veh.id,
                Trip.ended_at.isnot(None), Trip.ended_at <= started_at)
        .order_by(Trip.ended_at.desc())
        .first()
    )
    if not prev or prev.end_odometer_km is not None:
        return
    if prev.start_odometer_km is not None and start_odo < prev.start_odometer_km:
        logger.warning(
            f"Backfill skipped: trip {prev.id} started at {prev.start_odometer_km} km, "
            f"new start {start_odo} km is lower"
        )
        return
    prev.end_odometer_km = start_odo
    km = odo_delta_distance(prev.start_odometer_km, start_odo)
    if km is not None:
        prev.distance_km = km
    prev.updated_at = datetime.utcnow()
    logger.info(
        f"Backfilled end odometer on trip {prev.id} ({veh.reg_no}): "
        f"{start_odo} km, distance {prev.distance_km} km"
    )

@protected.post("/trips/start", response_model=TripOut)
def start_trip(payload: StartTripIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Start a new trip."""
    veh = db.query(Vehicle).filter(Vehicle.reg_no == payload.vehicle_reg).first()
    if not veh:
        veh = Vehicle(reg_no=payload.vehicle_reg)
        db.add(veh)
        db.flush()

    existing = db.query(Trip).filter(Trip.user_id == user.id, Trip.vehicle_id == veh.id, Trip.ended_at.is_(None)).first()
    if existing:
        raise HTTPException(400, "Det finns redan en pågående resa för detta fordon")

    started_at = payload.started_at or datetime.utcnow()
    ensure_no_overlap(db, user.id, veh.id, started_at, None)

    backfill_previous_end_odometer(db, user, veh, started_at, payload.start_odometer_km)

    trip = Trip(
        user_id=user.id,
        vehicle_id=veh.id,
        started_at=started_at,
        ended_at=None,
        start_odometer_km=payload.start_odometer_km,
        purpose=payload.purpose,
        business=payload.business,
        driver_name=payload.driver_name,
        start_address=payload.start_address,
        end_address=payload.end_address,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    logger.info(f"Trip started: ID={trip.id}, User={user.username}, Vehicle={veh.reg_no}")

    return TripOut(
        id=trip.id, vehicle_reg=veh.reg_no, started_at=trip.started_at, ended_at=None,
        distance_km=None, start_odometer_km=trip.start_odometer_km, end_odometer_km=None,
        purpose=trip.purpose, business=trip.business,
        driver_name=trip.driver_name, start_address=trip.start_address, end_address=trip.end_address
    )

@protected.post("/trips/finish", response_model=TripOut)
def finish_trip(payload: FinishTripIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Finish an active trip."""
    t: Optional[Trip] = None
    if payload.trip_id:
        t = db.query(Trip).filter(Trip.id == payload.trip_id, Trip.user_id == user.id).first()
        if not t:
            raise HTTPException(404, "Trip not found")
        if t.ended_at is not None:
            raise HTTPException(400, "Trip already finished")
    else:
        if not payload.vehicle_reg:
            raise HTTPException(400, "vehicle_reg eller trip_id krävs")
        veh = db.query(Vehicle).filter(Vehicle.reg_no == payload.vehicle_reg).first()
        if not veh:
            raise HTTPException(404, "Vehicle not found")
        t = db.query(Trip).filter(Trip.user_id == user.id, Trip.vehicle_id == veh.id, Trip.ended_at.is_(None)).order_by(Trip.started_at.desc()).first()
        if not t:
            raise HTTPException(404, "Ingen pågående resa att avsluta")

    ended_at = payload.ended_at or datetime.utcnow()
    end_odo = payload.end_odometer_km if payload.end_odometer_km is not None else t.end_odometer_km
    validate_trip(t.started_at, ended_at, t.start_odometer_km, end_odo, payload.distance_km)
    ensure_no_overlap(db, user.id, t.vehicle_id, t.started_at, ended_at, exclude_id=t.id)

    t.ended_at = ended_at
    if payload.end_odometer_km is not None:
        t.end_odometer_km = payload.end_odometer_km
    if payload.purpose is not None:
        t.purpose = payload.purpose
    if payload.business is not None:
        t.business = payload.business
    if payload.driver_name is not None and not t.driver_name:
        t.driver_name = payload.driver_name
    if payload.end_address is not None:
        t.end_address = payload.end_address

    km = payload.distance_km
    if km is None:
        km = odo_delta_distance(t.start_odometer_km, t.end_odometer_km)
    t.distance_km = km if km is not None else t.distance_km
    t.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(t)
    veh = db.query(Vehicle).get(t.vehicle_id)
    logger.info(f"Trip finished: ID={t.id}, User={user.username}, Distance={t.distance_km}km")

    return TripOut(
        id=t.id, vehicle_reg=veh.reg_no, started_at=t.started_at, ended_at=t.ended_at,
        distance_km=t.distance_km, start_odometer_km=t.start_odometer_km, end_odometer_km=t.end_odometer_km,
        purpose=t.purpose, business=t.business,
        driver_name=t.driver_name, start_address=t.start_address, end_address=t.end_address
    )

@protected.post("/trips", response_model=TripOut)
def create_trip(payload: TripIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a complete trip."""
    veh = db.query(Vehicle).filter(Vehicle.reg_no == payload.vehicle_reg).first()
    if not veh:
        veh = Vehicle(reg_no=payload.vehicle_reg)
        db.add(veh)
        db.flush()

    validate_trip(payload.started_at, payload.ended_at,
                  payload.start_odometer_km, payload.end_odometer_km, payload.distance_km)

    ensure_no_overlap(db, user.id, veh.id, payload.started_at, payload.ended_at)

    dist_km = payload.distance_km
    if dist_km is None and (payload.ended_at is not None):
        dist_km = odo_delta_distance(payload.start_odometer_km, payload.end_odometer_km)

    trip = Trip(
        user_id=user.id,
        vehicle_id=veh.id,
        started_at=payload.started_at,
        ended_at=payload.ended_at,
        start_odometer_km=payload.start_odometer_km,
        end_odometer_km=payload.end_odometer_km,
        distance_km=dist_km,
        purpose=payload.purpose,
        business=payload.business,
        driver_name=payload.driver_name,
        start_address=payload.start_address,
        end_address=payload.end_address,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    logger.info(f"Trip created: ID={trip.id}, User={user.username}")

    return TripOut(
        id=trip.id, vehicle_reg=veh.reg_no,
        started_at=trip.started_at, ended_at=trip.ended_at,
        distance_km=trip.distance_km,
        start_odometer_km=trip.start_odometer_km,
        end_odometer_km=trip.end_odometer_km,
        purpose=trip.purpose, business=trip.business,
        driver_name=trip.driver_name, start_address=trip.start_address, end_address=trip.end_address
    )

@protected.put("/trips/{trip_id}", response_model=TripOut)
def update_trip(trip_id: int, payload: TripIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update an existing trip."""
    trip = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == user.id).first()
    if not trip:
        raise HTTPException(404, "Trip not found")

    veh = db.query(Vehicle).filter(Vehicle.reg_no == payload.vehicle_reg).first()
    if not veh:
        veh = Vehicle(reg_no=payload.vehicle_reg)
        db.add(veh)
        db.flush()

    validate_trip(payload.started_at, payload.ended_at,
                  payload.start_odometer_km, payload.end_odometer_km, payload.distance_km)

    ensure_no_overlap(db, user.id, veh.id, payload.started_at, payload.ended_at, exclude_id=trip.id)

    dist_km = payload.distance_km
    if dist_km is None and (payload.ended_at is not None):
        dist_km = odo_delta_distance(payload.start_odometer_km, payload.end_odometer_km)

    trip.user_id = user.id
    trip.vehicle_id = veh.id
    trip.started_at = payload.started_at
    trip.ended_at = payload.ended_at
    trip.start_odometer_km = payload.start_odometer_km
    trip.end_odometer_km = payload.end_odometer_km
    trip.distance_km = dist_km
    trip.purpose = payload.purpose
    trip.business = payload.business
    trip.driver_name = payload.driver_name
    trip.start_address = payload.start_address
    trip.end_address = payload.end_address
    trip.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(trip)
    logger.info(f"Trip updated: ID={trip.id}, User={user.username}")

    return TripOut(
        id=trip.id,
        vehicle_reg=veh.reg_no,
        started_at=trip.started_at,
        ended_at=trip.ended_at,
        distance_km=trip.distance_km,
        start_odometer_km=trip.start_odometer_km,
        end_odometer_km=trip.end_odometer_km,
        purpose=trip.purpose,
        business=trip.business,
        driver_name=trip.driver_name, start_address=trip.start_address, end_address=trip.end_address
    )

@protected.delete("/trips/{trip_id}")
def delete_trip(trip_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a trip."""
    t = db.query(Trip).filter(Trip.id == trip_id, Trip.user_id == user.id).first()
    if not t:
        raise HTTPException(404, "Trip not found")
    db.delete(t)
    db.commit()
    logger.info(f"Trip deleted: ID={trip_id}, User={user.username}")
    return {"status": "deleted"}

@protected.get("/trips", response_model=None)
def list_trips(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    vehicle: Optional[FreeText] = Query(None),
    include_active: bool = Query(True),
):
    """List all trips for current user."""
    q = db.query(Trip, Vehicle).join(Vehicle, Trip.vehicle_id == Vehicle.id).filter(Trip.user_id == user.id)
    if vehicle: q = q.filter(Vehicle.reg_no == vehicle)
    if not include_active:
        q = q.filter(Trip.ended_at.isnot(None))

    res = []
    for t, v in q.order_by(Trip.started_at.desc()).limit(500).all():
        res.append({
            "id": t.id,
            "vehicle_reg": v.reg_no,
            "started_at": t.started_at,
            "ended_at": t.ended_at,
            "distance_km": t.distance_km,
            "start_odometer_km": t.start_odometer_km,
            "end_odometer_km": t.end_odometer_km,
            "purpose": t.purpose,
            "business": t.business,
            "driver_name": t.driver_name,
            "start_address": t.start_address,
            "end_address": t.end_address,
        })

    payload = jsonable_encoder(res)
    response = JSONResponse(content=payload)
    response.headers["Cache-Control"] = "no-store"
    return response

# ----- Templates (per user) -----
@protected.get("/templates", response_model=List[TemplateOut])
def list_templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all templates for current user."""
    tpls = db.query(TripTemplate).filter(TripTemplate.user_id == user.id).order_by(TripTemplate.name.asc()).all()
    out = []
    for t in tpls:
        out.append(TemplateOut(
            id=t.id,
            name=t.name,
            default_purpose=t.default_purpose,
            business=t.business,
            default_distance_km=t.default_distance_km,
            default_vehicle_reg=t.default_vehicle_reg,
            default_driver_name=t.default_driver_name,
            default_start_address=t.default_start_address,
            default_end_address=t.default_end_address,
        ))
    return out

@protected.post("/templates", response_model=TemplateOut)
def create_template(payload: TemplateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new template."""
    exists = db.query(TripTemplate).filter(TripTemplate.user_id == user.id, TripTemplate.name == payload.name).first()
    if exists:
        raise HTTPException(400, "En mall med detta namn finns redan")
    t = TripTemplate(
        user_id=user.id,
        name=payload.name,
        default_purpose=payload.default_purpose,
        business=payload.business,
        default_distance_km=payload.default_distance_km,
        default_vehicle_reg=payload.default_vehicle_reg,
        default_driver_name=payload.default_driver_name,
        default_start_address=payload.default_start_address,
        default_end_address=payload.default_end_address,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    logger.info(f"Template created: {t.name}, User={user.username}")
    return TemplateOut(
        id=t.id, name=t.name, default_purpose=t.default_purpose,
        business=t.business, default_distance_km=t.default_distance_km,
        default_vehicle_reg=t.default_vehicle_reg,
        default_driver_name=t.default_driver_name,
        default_start_address=t.default_start_address,
        default_end_address=t.default_end_address
    )

@protected.put("/templates/{tpl_id}", response_model=TemplateOut)
def update_template(tpl_id: int, payload: TemplateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update an existing template."""
    t = db.query(TripTemplate).filter(TripTemplate.id == tpl_id, TripTemplate.user_id == user.id).first()
    if not t:
        raise HTTPException(404, "Template not found")

    if payload.name != t.name:
        # Databasen kan räkna "Kund" och "kund" som samma namn: mallen själv undantas.
        exists = db.query(TripTemplate).filter(TripTemplate.user_id == user.id, TripTemplate.name == payload.name,
                                               TripTemplate.id != t.id).first()
        if exists:
            raise HTTPException(400, "En mall med detta namn finns redan")

    t.name = payload.name
    t.default_purpose = payload.default_purpose
    t.business = payload.business
    t.default_distance_km = payload.default_distance_km
    t.default_vehicle_reg = payload.default_vehicle_reg
    t.default_driver_name = payload.default_driver_name
    t.default_start_address = payload.default_start_address
    t.default_end_address = payload.default_end_address
    t.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(t)
    logger.info(f"Template updated: {t.name}, User={user.username}")
    return TemplateOut(
        id=t.id,
        name=t.name,
        default_purpose=t.default_purpose,
        business=t.business,
        default_distance_km=t.default_distance_km,
        default_vehicle_reg=t.default_vehicle_reg,
        default_driver_name=t.default_driver_name,
        default_start_address=t.default_start_address,
        default_end_address=t.default_end_address,
    )

@protected.delete("/templates/{tpl_id}")
def delete_template(tpl_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a template."""
    t = db.query(TripTemplate).filter(TripTemplate.id == tpl_id, TripTemplate.user_id == user.id).first()
    if not t:
        raise HTTPException(404, "Template not found")
    db.delete(t)
    db.commit()
    logger.info(f"Template deleted: ID={tpl_id}, User={user.username}")
    return {"status": "deleted"}

# ----- Exports (per user) -----
@protected.get("/exports/journal.csv")
def export_csv(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    vehicle: Optional[FreeText] = Query(None),
    year: Optional[int] = Query(None, ge=1, le=9998),  # år + 1 ska också gå att räkna med
):
    """Export trips as CSV."""
    import csv
    from io import StringIO

    q = db.query(Trip, Vehicle).join(Vehicle, Trip.vehicle_id == Vehicle.id).filter(Trip.user_id == user.id)
    if vehicle: q = q.filter(Vehicle.reg_no == vehicle)
    if year:
        q = q.filter(Trip.started_at >= swedish_year_start(year), Trip.started_at < swedish_year_start(year + 1))
    q = q.filter(Trip.ended_at.isnot(None))

    output = StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow([
        "År", "Regnr", "Datum", "Startadress", "Slutadress",
        "Start mätarställning", "Slut mätarställning", "Antal km", "Ärende/Syfte", "Förare", "Tjänst/Privat"
    ])

    for t, v in q.order_by(Trip.started_at.asc()).all():
        started = to_swedish_time(t.started_at) if t.started_at else None
        datum = started.strftime('%Y-%m-%d') if started else ""
        writer.writerow([
            started.year if started else "",
            v.reg_no, datum,
            t.start_address or "",
            t.end_address or "",
            # csv skriver None som tomt fält; 0 ska stå kvar.
            t.start_odometer_km, t.end_odometer_km,
            t.distance_km,
            t.purpose or "",
            t.driver_name or "",
            "Tjänst" if t.business else "Privat",
        ])

    csv_bytes = output.getvalue().encode('utf-8-sig')
    logger.info(f"CSV export for user: {user.username}")
    return Response(content=csv_bytes, media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=korjournal.csv"})

@protected.get("/exports/journal.pdf")
def export_pdf_endpoint(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    vehicle: Optional[FreeText] = Query(None),
    year: Optional[int] = Query(None, ge=1, le=9998),  # år + 1 ska också gå att räkna med
):
    """Export trips as PDF – always for a specific year, by default the current one."""
    if year is None:
        year = to_swedish_time(datetime.utcnow()).year
    start = swedish_year_start(year)
    end = swedish_year_start(year + 1)

    q = (
        db.query(Trip, Vehicle)
        .join(Vehicle, Trip.vehicle_id == Vehicle.id)
        .filter(Trip.user_id == user.id)
        .filter(Trip.started_at >= start, Trip.started_at < end)
        .filter(Trip.ended_at.isnot(None))
        .order_by(Trip.started_at.asc())
    )
    if vehicle:
        q = q.filter(Vehicle.reg_no == vehicle)

    rows = []
    for t, v in q.all():
        rows.append({
            "datum": to_swedish_time(t.started_at).strftime('%Y-%m-%d') if t.started_at else "",
            "regnr": v.reg_no,
            "driver": t.driver_name or "",
            "start_odo": t.start_odometer_km,
            "end_odo": t.end_odometer_km,
            "km": t.distance_km,
            "syfte": t.purpose or "",
            "tjanst": t.business,
            "start_adress": t.start_address or "",
            "slut_adress": t.end_address or "",
        })

    if not rows:
        raise HTTPException(404, f"Inga resor hittades för år {year}")

    pdf_bytes = render_journal_pdf(rows)
    filename = f"korjournal_{year}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# Register protected routes
app.include_router(protected)
