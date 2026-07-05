"""
部门模型
"""
from sqlalchemy import Column, String, Integer, Index
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, TimestampModel


class Department(BaseModel, TimestampModel):
    """部门表"""
    __tablename__ = "departments"

    tenant_id = Column(Integer, nullable=False, index=True)
    name = Column(String(128), nullable=False, comment="部门名称")
    code = Column(String(64), nullable=False, comment="部门编码")
    parent_id = Column(Integer, nullable=True, index=True)
    leader_user_id = Column(Integer, nullable=True, comment="部门负责人")
    description = Column(String(512), default="", comment="描述")

    # 索引
    __table_args__ = (
        Index("uk_tenant_code", "tenant_id", "code", unique=True),
    )

    # 关系
    tenant = relationship(
        "Tenant",
        primaryjoin="Department.tenant_id == Tenant.id",
        foreign_keys="Department.tenant_id",
        viewonly=True,
        back_populates="departments"
    )
    parent = relationship(
        "Department",
        primaryjoin="Department.parent_id == Department.id",
        foreign_keys=[parent_id],
        remote_side="Department.id",
        viewonly=True,
        back_populates="children"
    )
    children = relationship(
        "Department",
        primaryjoin="Department.id == Department.parent_id",
        foreign_keys=[parent_id],
        lazy="dynamic",
        viewonly=False,
        back_populates="parent"
    )
    leader = relationship(
        "User",
        primaryjoin="Department.leader_user_id == User.id",
        foreign_keys="Department.leader_user_id",
        viewonly=True,
        back_populates="led_departments"
    )
    users = relationship(
        "User",
        primaryjoin="Department.id == User.department_id",
        foreign_keys="User.department_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="department"
    )
    knowledge_bases = relationship(
        "KnowledgeBase",
        primaryjoin="Department.id == KnowledgeBase.department_id",
        foreign_keys="KnowledgeBase.department_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="department"
    )

    def __repr__(self):
        return f"<Department(id={self.id}, name={self.name}, tenant_id={self.tenant_id})>"
