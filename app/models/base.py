"""
基础模型
"""
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer
from app import Base


class BaseModel(Base):
    """基础模型 - 包含 id 主键"""
    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)


class TimestampModel:
    """时间戳混入模型"""

    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
