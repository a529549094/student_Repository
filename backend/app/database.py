# SQLAlchemy 引擎、会话及声明式模型基类配置。
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL


class Base(DeclarativeBase):
    """所有 ORM 模型的声明式基类。"""


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """为每个请求提供独立会话，并确保请求结束后释放连接。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
