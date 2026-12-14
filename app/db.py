from datetime import datetime, timezone

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, create_engine)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from .config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    plan = Column(String, default="free")  # free | pro
    created_at = Column(DateTime(timezone=True), default=_now)
    trades = relationship("Trade", back_populates="owner", cascade="all, delete")


class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False)  # buy | sell
    pnl = Column(Float, nullable=False)  # account currency
    risk = Column(Float, nullable=False)  # amount risked at entry (> 0)
    followed_plan = Column(Boolean, default=True)
    emotion = Column(String, default="calm")  # calm, fear, greed, revenge, fomo, bored
    note = Column(String, default="")
    closed_at = Column(DateTime(timezone=True), default=_now)
    owner = relationship("User", back_populates="trades")


def init_db():
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
