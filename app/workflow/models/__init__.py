"""
工作流模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON
from app.models.base import BaseModel, TimestampModel


class WorkflowApplication(BaseModel, TimestampModel):
    """工作流应用"""
    __tablename__ = "workflow_application"

    tenant_id = Column(Integer, nullable=False, index=True)
    name = Column(String(128), nullable=False, index=True)
    desc = Column(String(512), default="")
    type = Column(String(32), default="SIMPLE")  # SIMPLE / WORK_FLOW
    work_flow = Column(JSON, default=dict)  # {nodes: [], edges: []}
    model_id = Column(Integer, nullable=True)
    status = Column(Integer, default=0)  # 0=未发布, 1=已发布
    prologue = Column(Text, default="")  # 开场白

    # 知识库配置
    knowledge_setting = Column(JSON, default=dict)

    # 模型配置
    model_setting = Column(JSON, default=dict)
    model_params_setting = Column(JSON, default=dict)


class WorkflowChatSession(BaseModel, TimestampModel):
    """工作流对话会话"""
    __tablename__ = "workflow_chat_session"

    application_id = Column(Integer, ForeignKey("workflow_application.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=False)
    status = Column(Integer, default=1)


class WorkflowChatMessage(BaseModel):
    """工作流对话消息"""
    __tablename__ = "workflow_chat_message"

    session_id = Column(Integer, ForeignKey("workflow_chat_session.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False)  # user / assistant
    content = Column(Text, nullable=False)
    details = Column(JSON, default=dict)  # 执行详情
    run_time = Column(Integer, default=0)  # 执行时间(ms)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
