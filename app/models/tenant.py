"""
租户模型
"""
from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel, TimestampModel


class TenantStatus(enum.Enum):
    """租户状态"""
    ACTIVE = 1
    INACTIVE = 0


class Tenant(BaseModel, TimestampModel):
    """租户表"""
    __tablename__ = "tenants"

    name = Column(String(128), nullable=False, comment="租户名称")
    code = Column(String(64), unique=True, nullable=False, comment="租户编码")
    status = Column(Integer, default=TenantStatus.ACTIVE.value, comment="状态: 1=正常 0=禁用")
    description = Column(String(512), default="", comment="描述")

    # 关系（一对多集合，viewonly=False 支持 .append/.remove）
    users = relationship(
        "User",
        primaryjoin="Tenant.id == User.tenant_id",
        foreign_keys="User.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )
    departments = relationship(
        "Department",
        primaryjoin="Tenant.id == Department.tenant_id",
        foreign_keys="Department.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )
    knowledge_bases = relationship(
        "KnowledgeBase",
        primaryjoin="Tenant.id == KnowledgeBase.tenant_id",
        foreign_keys="KnowledgeBase.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )
    documents = relationship(
        "Document",
        primaryjoin="Tenant.id == Document.tenant_id",
        foreign_keys="Document.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )
    chat_sessions = relationship(
        "ChatSession",
        primaryjoin="Tenant.id == ChatSession.tenant_id",
        foreign_keys="ChatSession.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )
    token_usages = relationship(
        "TokenUsage",
        primaryjoin="Tenant.id == TokenUsage.tenant_id",
        foreign_keys="TokenUsage.tenant_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="tenant"
    )

    def __repr__(self):
        return f"<Tenant(id={self.id}, name={self.name}, code={self.code})>"
