"""
工作流 API
"""
from fastapi import APIRouter

from app.workflow.api import application, chat

router = APIRouter()

router.include_router(application.router, prefix="/applications", tags=["工作流应用"])
router.include_router(chat.router, prefix="/chat", tags=["工作流对话"])
