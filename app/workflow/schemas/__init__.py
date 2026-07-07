"""
工作流 Pydantic Schema
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class WorkflowNodeSchema(BaseModel):
    """工作流节点"""
    id: str
    type: str
    x: int = 0
    y: int = 0
    properties: Dict[str, Any] = Field(default_factory=dict)


class WorkflowEdgeSchema(BaseModel):
    """工作流边"""
    id: str
    source: str
    target: str
    sourceAnchor: str = "bottom"
    targetAnchor: str = "top"


class WorkflowFlowSchema(BaseModel):
    """工作流配置"""
    nodes: List[WorkflowNodeSchema] = []
    edges: List[WorkflowEdgeSchema] = []


class ApplicationCreate(BaseModel):
    """创建应用"""
    name: str = Field(..., min_length=1, max_length=128)
    desc: str = ""
    type: str = "SIMPLE"
    prologue: str = ""
    model_id: Optional[int] = None
    knowledge_setting: Dict[str, Any] = {}
    model_setting: Dict[str, Any] = {}
    model_params_setting: Dict[str, Any] = {}


class ApplicationUpdate(BaseModel):
    """更新应用"""
    name: Optional[str] = Field(None, max_length=128)
    desc: Optional[str] = None
    type: Optional[str] = None
    prologue: Optional[str] = None
    model_id: Optional[int] = None
    status: Optional[int] = None
    work_flow: Optional[Dict[str, Any]] = None
    knowledge_setting: Optional[Dict[str, Any]] = None
    model_setting: Optional[Dict[str, Any]] = None
    model_params_setting: Optional[Dict[str, Any]] = None


class ApplicationResponse(BaseModel):
    """应用响应"""
    id: int
    name: str
    desc: str
    type: str
    status: int
    prologue: str
    model_id: Optional[int]
    work_flow: Dict[str, Any]
    knowledge_setting: Dict[str, Any]
    model_setting: Dict[str, Any]
    model_params_setting: Dict[str, Any]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    """发送消息"""
    application_id: int
    message: str
    stream: bool = False


class ChatMessageResponse(BaseModel):
    """消息响应"""
    answer: str
    details: Dict[str, Any]
    run_time: int
