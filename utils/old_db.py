"""
Database models and initialization using SQLAlchemy ORM.
Handles all database operations for AI Life Dashboard.
"""

import os
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    DateTime, Date, Text, Boolean, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# ── Database setup ──────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "database.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ── ORM Models ───────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id             = Column(Integer, primary_key=True, index=True)
    username       = Column(String(50), unique=True, nullable=False)
    email          = Column(String(120), unique=True, nullable=False)
    password_hash  = Column(String(256), nullable=False)
    monthly_budget = Column(Float, default=0.0)          # ← persisted budget
    created_at     = Column(DateTime, default=datetime.utcnow)

    tasks    = relationship("Task",    back_populates="user", cascade="all, delete")
    habits   = relationship("Habit",   back_populates="user", cascade="all, delete")
    expenses = relationship("Expense", back_populates="user", cascade="all, delete")
    goals    = relationship("Goal",    back_populates="user", cascade="all, delete")


class Task(Base):
    __tablename__ = "tasks"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    task_name  = Column(String(200), nullable=False)
    category   = Column(String(50), default="General")
    priority   = Column(String(20), default="Medium")   # Low / Medium / High
    due_date   = Column(Date, nullable=True)
    status     = Column(String(20), default="Pending")  # Pending / Completed
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="tasks")


class Habit(Base):
    __tablename__ = "habits"
    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    habit_name      = Column(String(200), nullable=False)
    streak          = Column(Integer, default=0)
    completion_date = Column(Date, nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)

    user       = relationship("User",        back_populates="habits")
    check_ins  = relationship("HabitCheckIn", back_populates="habit", cascade="all, delete")


class HabitCheckIn(Base):
    __tablename__ = "habit_checkins"
    id       = Column(Integer, primary_key=True, index=True)
    habit_id = Column(Integer, ForeignKey("habits.id"), nullable=False)
    date     = Column(Date, default=datetime.utcnow().date)

    habit = relationship("Habit", back_populates="check_ins")


class Expense(Base):
    __tablename__ = "expenses"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount      = Column(Float, nullable=False)
    category    = Column(String(50), default="Other")
    description = Column(Text, nullable=True)
    date        = Column(Date, default=datetime.utcnow().date)
    created_at  = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="expenses")


class Goal(Base):
    __tablename__ = "goals"
    id        = Column(Integer, primary_key=True, index=True)
    user_id   = Column(Integer, ForeignKey("users.id"), nullable=False)
    goal_name = Column(String(200), nullable=False)
    target    = Column(Float, default=100.0)
    progress  = Column(Float, default=0.0)
    deadline  = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="goals")


# ── DB helpers ───────────────────────────────────────────────────────────────

def init_db():
    """Create all tables and run lightweight column migrations."""
    Base.metadata.create_all(bind=engine)
    # Migrate: add monthly_budget column if it doesn't exist yet (for existing DBs)
    with engine.connect() as conn:
        from sqlalchemy import text
        try:
            conn.execute(text("ALTER TABLE users ADD COLUMN monthly_budget REAL DEFAULT 0.0"))
            conn.commit()
        except Exception:
            pass   # column already exists – that's fine


def get_session():
    """Return a new SQLAlchemy session."""
    return SessionLocal()


# ── Budget helpers ────────────────────────────────────────────────────────────

def get_user_budget(user_id: int) -> float:
    """Read the persisted monthly budget for a user."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.id == user_id).first()
        return user.monthly_budget if user else 0.0
    finally:
        session.close()


def set_user_budget(user_id: int, budget: float) -> None:
    """Persist the monthly budget for a user."""
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.id == user_id).first()
        if user:
            user.monthly_budget = budget
            session.commit()
    finally:
        session.close()
