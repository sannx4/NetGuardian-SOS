# backend/models.py
import os
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    Float,
    create_engine
)
from sqlalchemy.orm import declarative_base, sessionmaker

# ---------------------------------------------------------------------
# ✅ SQLAlchemy base setup
# ---------------------------------------------------------------------
Base = declarative_base()

# ---------------------------------------------------------------------
# ✅ SOS Events Table
# ---------------------------------------------------------------------
class SOSEvent(Base):
    __tablename__ = "sos_events"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="triggered")
    video_path = Column(String, nullable=True)


# ---------------------------------------------------------------------
# ✅ Notifications Table (for network-based agent alerts)
# ---------------------------------------------------------------------
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    sos_id = Column(Integer, nullable=False)
    target_device_id = Column(String, nullable=True)
    target_ip = Column(String, nullable=True)
    sent_at = Column(DateTime, default=datetime.utcnow)
    delivered = Column(Boolean, default=False)
    responded = Column(Boolean, default=False)
    response = Column(String, nullable=True)


# ---------------------------------------------------------------------
# ✅ Agents Table (with GPS + snapshot support)
# ---------------------------------------------------------------------
class Agent(Base):
    __tablename__ = "agents"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, unique=True, index=True)
    last_ip = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)   # stored in E.164 format
    consent_sms = Column(Boolean, default=False)   # explicit opt-in for SMS
    last_seen = Column(DateTime, default=datetime.utcnow)
    opt_out_at = Column(DateTime, nullable=True)

    # 🌍 GPS + Snapshot fields
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    snapshot_url = Column(String, nullable=True)


# ---------------------------------------------------------------------
# ✅ SMS Notifications Table (for Fast2SMS / Telegram tracking)
# ---------------------------------------------------------------------
class SMSNotification(Base):
    __tablename__ = "sms_notifications"

    id = Column(Integer, primary_key=True, index=True)
    sos_id = Column(Integer, nullable=False)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    phone_number = Column(String, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)
    delivered = Column(Boolean, default=False)
    provider_response = Column(Text, nullable=True)


# ---------------------------------------------------------------------
# ✅ Database Engine + Session
# ---------------------------------------------------------------------
DB_PATH = os.path.join(os.path.dirname(__file__), "sos.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(bind=engine)


# ---------------------------------------------------------------------
# ✅ Initialize / Rebuild DB
# ---------------------------------------------------------------------
def init_db():
    print("Initializing DB and creating tables...")
    Base.metadata.create_all(bind=engine)
