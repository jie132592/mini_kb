"""
用户模型
"""
from sqlalchemy import Column, String, Integer, Index
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, TimestampModel


class UserRole:
    """用户角色常量"""
    SUPER_ADMIN = "super_admin"      # 超级管理员（系统级）
    TENANT_ADMIN = "tenant_admin"  # 租户管理员
    MEMBER = "member"               # 普通成员


class User(BaseModel, TimestampModel):
    """用户表"""
    __tablename__ = "users"

    tenant_id = Column(Integer, nullable=False, index=True)
    department_id = Column(Integer, nullable=True, index=True)
    username = Column(String(64), nullable=False, comment="用户名")
    email = Column(String(128), nullable=False, comment="邮箱")
    password = Column(String(256), nullable=False, comment="密码hash")
    role = Column(String(32), default=UserRole.MEMBER, comment="角色: super_admin/tenant_admin/member")
    is_active = Column(Integer, default=1, comment="是否激活: 1=是 0=否")
    is_super_admin = Column(Integer, default=0, comment="是否超级管理员: 1=是 0=否")
    is_tenant_admin = Column(Integer, default=0, comment="是否租户管理员: 1=是 0=否")
    last_login_at = Column(String(64), default="", comment="最后登录时间")

    # 索引
    __table_args__ = (
        Index("uk_tenant_username", "tenant_id", "username", unique=True),
    )

    # 关系
    tenant = relationship(
        "Tenant",
        primaryjoin="User.tenant_id == Tenant.id",
        foreign_keys="User.tenant_id",
        viewonly=True,
        back_populates="users"
    )
    department = relationship(
        "Department",
        primaryjoin="User.department_id == Department.id",
        foreign_keys="User.department_id",
        viewonly=True,
        back_populates="users"
    )
    knowledge_bases = relationship(
        "KnowledgeBase",
        primaryjoin="User.id == KnowledgeBase.user_id",
        foreign_keys="KnowledgeBase.user_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="creator"
    )
    documents = relationship(
        "Document",
        primaryjoin="User.id == Document.user_id",
        foreign_keys="Document.user_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="uploader"
    )
    led_departments = relationship(
        "Department",
        primaryjoin="User.id == Department.leader_user_id",
        foreign_keys="Department.leader_user_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="leader"
    )

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, tenant_id={self.tenant_id}, role={self.role})>"
