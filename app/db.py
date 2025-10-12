"""
db.py — простой модуль для работы с базой данных.

- engine: подключение к SQLite (файл store.db в корне проекта).
- SessionLocal: фабрика сессий SQLAlchemy.
- Base: базовый класс для ORM-моделей.
- init_db(): создаёт таблицы (на этапе v1 мы не используем миграции — будет в этапе 3).
- get_db(): зависимость для FastAPI — выдаёт и закрывает сессию на каждый запрос.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from typing import Generator

# Подключение к SQLite. Файл создастся автоматически.
DATABASE_URL = "sqlite:///./store.db"

# Для SQLite в одном процессе нужны connect_args, иначе падения в некоторых окружениях.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    future=True,
)

# Фабрика сессий (без авто-коммита/авто-флаша — всё под контролем кода).
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)

class Base(DeclarativeBase):
    """База для декларативных ORM-моделей."""
    pass

def init_db() -> None:
    """Создаём таблицы по ORM-моделям (v1 без Alembic)."""
    from app import models  # импортирует модели, чтобы Base знала о них
    Base.metadata.create_all(bind=engine)

def get_db() -> Generator:
    """
    Зависимость FastAPI: даём сессию на время запроса.
    Гарантированно закрываем сессию после обработки.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
