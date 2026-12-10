"""One schema for PostgreSQL (Docker) and SQLite (quick local launch/tests)."""
import time
from sqlalchemy import (create_engine, event, String, Text, Integer, ForeignKey,
                        UniqueConstraint, Boolean, JSON)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))


class Session(Base):
    __tablename__ = 'sessions'
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'))
    expires_at: Mapped[int] = mapped_column(Integer)


class Quest(Base):
    __tablename__ = 'quests'
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    prologue: Mapped[str] = mapped_column(Text, default='', server_default='')
    epilogue: Mapped[str] = mapped_column(Text, default='', server_default='')
    category: Mapped[str] = mapped_column(String(30))
    minutes: Mapped[int] = mapped_column(Integer)
    published: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    code: Mapped[str] = mapped_column(String(16), unique=True)
    created_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))


class Step(Base):
    __tablename__ = 'steps'
    __table_args__ = (UniqueConstraint('quest_id', 'position'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    quest_id: Mapped[int] = mapped_column(ForeignKey('quests.id', ondelete='CASCADE'))
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(100))
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(String(200))
    hint: Mapped[str] = mapped_column(Text, default='')
    reveal: Mapped[str] = mapped_column(Text, default='', server_default='')


class Run(Base):
    __tablename__ = 'runs'
    __table_args__ = (UniqueConstraint('user_id', 'quest_id'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    quest_id: Mapped[int] = mapped_column(ForeignKey('quests.id'))
    current: Mapped[int] = mapped_column(default=0)
    mistakes: Mapped[int] = mapped_column(default=0)
    hinted_steps: Mapped[list] = mapped_column(JSON, default=list)
    version: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))
    finished_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Attempt(Base):
    __tablename__ = 'attempts'
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey('runs.id', ondelete='CASCADE'))
    step_id: Mapped[int] = mapped_column(ForeignKey('steps.id'))
    correct: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))


class AIGeneration(Base):
    __tablename__ = 'ai_generations'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    prompt: Mapped[str] = mapped_column(Text)
    result: Mapped[dict] = mapped_column(JSON)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))


def make_database(url):
    options = {'check_same_thread': False, 'timeout': 20} if url.startswith('sqlite') else {}
    engine = create_engine(url, connect_args=options, pool_pre_ping=True)
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def foreign_keys(connection, _):
            connection.execute('PRAGMA foreign_keys=ON')
    return engine, sessionmaker(engine, expire_on_commit=False)
