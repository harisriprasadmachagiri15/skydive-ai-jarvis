import os
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET", "LOCAL-ONLY-change-this-secret-before-use")
JWT_ALGORITHM = "HS256"
TOKEN_MINUTES = 60 * 12
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./skydive_local.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default="customer")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Operator(Base):
    __tablename__ = "operators"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    verification_status: Mapped[str] = mapped_column(String(50), default="DEMO_UNVERIFIED")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)

class Package(Base):
    __tablename__ = "packages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    operator_id: Mapped[int] = mapped_column(ForeignKey("operators.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    price_minor: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)

class BookingEnquiry(Base):
    __tablename__ = "booking_enquiries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    operator_id: Mapped[int] = mapped_column(ForeignKey("operators.id"))
    package_id: Mapped[int] = mapped_column(ForeignKey("packages.id"))
    preferred_date: Mapped[str] = mapped_column(String(30))
    party_size: Mapped[int] = mapped_column(Integer)
    customer_note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(50), default="PENDING_OPERATOR_CONFIRMATION")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(Operator).count() == 0:
            op = Operator(name="DEMO Operator — replace with contracted provider", location="Example location, India",
                          description="Fictional development record. Not a real operator or available service.",
                          verification_status="DEMO_UNVERIFIED", is_demo=True)
            db.add(op)
            db.flush()
            db.add(Package(operator_id=op.id, name="DEMO Tandem enquiry package",
                           description="Illustrative package only. No real price or availability.",
                           price_minor=None, currency="INR", is_demo=True))
            db.commit()
    finally:
        db.close()

seed_demo_data()

app = FastAPI(title="SKYDIVE AI + JARVIS API", version="0.1.0",
              description="MVP starter. Demo listings are not real operators or live availability.")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
                   allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["*"])

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class BookingIn(BaseModel):
    operator_id: int
    package_id: int
    preferred_date: str = Field(min_length=4, max_length=30)
    party_size: int = Field(ge=1, le=20)
    customer_note: str = Field(default="", max_length=1000)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    assistant: str = "skydive"

def token_for(user: User):
    exp = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": str(user.id), "role": user.role, "exp": exp}, JWT_SECRET, algorithm=JWT_ALGORITHM)

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        uid = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def owner_only(user: User = Depends(current_user)):
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="Owner access required")
    return user

def audit(db: Session, actor: Optional[int], action: str, detail: str = ""):
    db.add(AuditLog(actor_user_id=actor, action=action, detail=detail[:2000]))
    db.commit()

@app.get("/health")
def health():
    return {"status": "ok", "service": "skydive-ai-api", "mode": "MVP"}

@app.post("/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=body.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(email=body.email.lower(), password_hash=pwd_context.hash(body.password), role="customer")
    db.add(user); db.commit(); db.refresh(user)
    audit(db, user.id, "user.register", "Customer account created")
    return {"access_token": token_for(user), "token_type": "bearer", "role": user.role}

@app.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=body.email.lower()).first()
    if not user or not pwd_context.verify(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": token_for(user), "token_type": "bearer", "role": user.role}

@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}

@app.get("/operators")
def operators(q: str = "", db: Session = Depends(get_db)):
    query = db.query(Operator)
    if q:
        query = query.filter(Operator.location.ilike(f"%{q}%") | Operator.name.ilike(f"%{q}%"))
    rows = query.all()
    return [{"id": x.id, "name": x.name, "location": x.location, "description": x.description,
             "verification_status": x.verification_status, "is_demo": x.is_demo,
             "source_url": x.source_url} for x in rows]

@app.get("/packages")
def packages(db: Session = Depends(get_db)):
    rows = db.query(Package).all()
    return [{"id": x.id, "operator_id": x.operator_id, "name": x.name, "description": x.description,
             "price_minor": x.price_minor, "currency": x.currency, "is_demo": x.is_demo} for x in rows]

@app.get("/availability/{operator_id}")
def availability(operator_id: int, db: Session = Depends(get_db)):
    if not db.get(Operator, operator_id):
        raise HTTPException(status_code=404, detail="Operator not found")
    live_enabled = os.getenv("LIVE_OPERATOR_API_ENABLED", "false").lower() == "true"
    # A real adapter is intentionally not implemented. Never infer availability from demo records.
    return {"operator_id": operator_id, "status": "UNKNOWN_NOT_CONNECTED",
            "message": "No contracted live operator availability adapter is configured.",
            "live_integration_enabled": live_enabled}

@app.post("/booking-enquiries")
def create_enquiry(body: BookingIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    operator = db.get(Operator, body.operator_id)
    package = db.get(Package, body.package_id)
    if not operator or not package or package.operator_id != operator.id:
        raise HTTPException(status_code=404, detail="Operator/package combination not found")
    enquiry = BookingEnquiry(user_id=user.id, operator_id=operator.id, package_id=package.id,
                             preferred_date=body.preferred_date, party_size=body.party_size,
                             customer_note=body.customer_note,
                             status="PENDING_OPERATOR_CONFIRMATION")
    db.add(enquiry); db.commit(); db.refresh(enquiry)
    audit(db, user.id, "booking.enquiry_created", f"Enquiry {enquiry.id}; no reservation confirmed")
    return {"id": enquiry.id, "status": enquiry.status,
            "message": "Enquiry received. This is NOT a confirmed reservation. The operator must confirm directly."}

@app.get("/owner/summary")
def owner_summary(db: Session = Depends(get_db), user: User = Depends(owner_only)):
    audit(db, user.id, "owner.summary_viewed", "")
    return {"users": db.query(User).count(), "operators": db.query(Operator).count(),
            "booking_enquiries": db.query(BookingEnquiry).count(),
            "confirmed_bookings": 0,
            "note": "MVP has no live operator booking integration; enquiries are not confirmed bookings."}

@app.get("/owner/audit")
def owner_audit(db: Session = Depends(get_db), user: User = Depends(owner_only)):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(100).all()
    return [{"id": x.id, "actor_user_id": x.actor_user_id, "action": x.action,
             "detail": x.detail, "created_at": x.created_at.isoformat()} for x in rows]

SYSTEM_PROMPT = """You are SKYDIVE AI, a trustworthy discovery and booking-enquiry assistant.
Only use supplied application data. Never invent operators, prices, availability, credentials or confirmed reservations.
Clearly label demo records. The API has no live operator availability adapter. Never claim a jump is booked.
Do not assess medical fitness, weather safety, equipment readiness, aircraft readiness or jump authorization.
Refer safety, medical and operational questions to the contracted operator and qualified professionals.
Do not collect sensitive medical details in chat. Do not promise refunds; explain that operator policy governs.
For owner assistant requests, only summarize data returned by authorized owner endpoints. Never reveal private owner data to customers."""

@app.post("/ai/chat")
async def ai_chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    assistant = body.assistant.lower()
    if assistant == "jarvis" and user.role != "owner":
        raise HTTPException(status_code=403, detail="JARVIS is restricted to business owners")
    context = "Catalogue records in this MVP are demo-only. Availability is UNKNOWN_NOT_CONNECTED. Booking enquiries are not confirmed reservations."
    answer = None
    if os.getenv("OPENAI_API_KEY"):
        try:
            from agents import Agent, Runner
            agent = Agent(
                name="JARVIS" if assistant == "jarvis" else "SKYDIVE AI",
                instructions=SYSTEM_PROMPT + "\n" + context +
                ("\nYou are the private owner assistant. Do not claim access to reports unless explicitly supplied." if assistant == "jarvis" else ""),
                model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            )
            result = await Runner.run(agent, body.message)
            answer = result.final_output
        except Exception:
            # Do not leak provider exceptions or secrets to the client.
            answer = None
    if answer is None:
        answer = ("JARVIS is running in local fallback mode. Connect OPENAI_API_KEY to enable model responses. "
                  "I can help plan approved digital workflows, but I cannot perform live bookings or operational decisions."
                  if assistant == "jarvis" else
                  "SKYDIVE AI is running in local fallback mode. I can explain the demo workflow, but this catalogue is not live. "
                  "No operator availability is connected and no reservation can be confirmed here.")
    audit(db, user.id, f"ai.chat.{assistant}", "Message processed; message content intentionally not logged")
    return {"assistant": assistant, "answer": answer, "mode": "openai_agents_sdk" if os.getenv("OPENAI_API_KEY") else "local_fallback"}

