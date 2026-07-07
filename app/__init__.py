"""
数据库连接模块
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from contextvars import ContextVar
from typing import AsyncGenerator

from config import settings

# 同步引擎（用于创建表等操作）
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# 同步 SessionFactory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 异步上下文变量
_db_session: ContextVar[Session] = ContextVar("db_session", default=None)


def get_db() -> Session:
    """获取数据库会话（同步版本，用于依赖注入）"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # 不要在这里 close，交给调用方管理


class DBSession:
    """数据库会话管理器"""

    def __init__(self):
        self._session: Session = None

    def __enter__(self) -> Session:
        self._session = SessionLocal()
        return self._session

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._session:
            if exc_type is None:
                self._session.commit()
            else:
                self._session.rollback()
            self._session.close()


def get_db_session():
    """获取数据库会话的上下文管理器"""
    return DBSession()


Base = declarative_base()


def init_db():
    """初始化数据库（创建所有表）"""
    # 导入所有模型以确保它们被注册
    from app.models import tenant, user, knowledge, chat
    from app.workflow.models import WorkflowApplication, WorkflowChatSession, WorkflowChatMessage

    Base.metadata.create_all(bind=engine)
