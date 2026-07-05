"""
对话相关模型
"""
from sqlalchemy import Column, String, Integer, Text, JSON, Index
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, TimestampModel


class ChatSession(BaseModel, TimestampModel):
    """对话会话表"""
    __tablename__ = "chat_sessions"

    tenant_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    kb_id = Column(Integer, nullable=True, index=True)
    title = Column(String(256), default="新对话", comment="会话标题")
    is_active = Column(Integer, default=1, comment="是否活跃: 1=是 0=否")

    # 关系
    tenant = relationship(
        "Tenant",
        primaryjoin="ChatSession.tenant_id == Tenant.id",
        foreign_keys=[tenant_id],
        viewonly=True
    )
    user = relationship(
        "User",
        primaryjoin="ChatSession.user_id == User.id",
        foreign_keys=[user_id],
        viewonly=True
    )
    knowledge_base = relationship(
        "KnowledgeBase",
        primaryjoin="ChatSession.kb_id == KnowledgeBase.id",
        foreign_keys=[kb_id],
        viewonly=True
    )
    messages = relationship(
        "ChatMessage",
        primaryjoin="ChatSession.id == ChatMessage.session_id",
        foreign_keys="ChatMessage.session_id",
        lazy="dynamic",
        viewonly=False,
        back_populates="session"
    )
    token_usages = relationship(
        "TokenUsage",
        primaryjoin="ChatSession.id == TokenUsage.session_id",
        foreign_keys="TokenUsage.session_id",
        lazy="dynamic",
        viewonly=False
    )

    def __repr__(self):
        return f"<ChatSession(id={self.id}, title={self.title})>"


class ChatMessage(BaseModel, TimestampModel):
    """对话消息表"""
    __tablename__ = "chat_messages"

    session_id = Column(Integer, nullable=False, index=True)
    role = Column(String(32), nullable=False, comment="角色: user/assistant/system")
    content = Column(Text, nullable=False, comment="消息内容")
    meta = Column(JSON, default=dict, comment="扩展信息，如引用的段落列表")

    # 索引
    __table_args__ = (
        Index("idx_session_id", "session_id"),
    )

    # 关系
    session = relationship(
        "ChatSession",
        primaryjoin="ChatMessage.session_id == ChatSession.id",
        foreign_keys=[session_id],
        viewonly=True,
        back_populates="messages"
    )

    def __repr__(self):
        return f"<ChatMessage(id={self.id}, role={self.role}, session_id={self.session_id})>"
