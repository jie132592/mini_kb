"""
工作流应用 API
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import get_db
from app.api.deps import get_current_user, CurrentUser
from app.workflow.schemas import (
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationResponse
)

router = APIRouter()


@router.get("")
def list_applications(
    page: int = 1,
    page_size: int = 20,
    keyword: str = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取应用列表"""
    from app.workflow.models import WorkflowApplication

    query = db.query(WorkflowApplication).filter(
        WorkflowApplication.tenant_id == current_user.tenant_id
    )

    if keyword:
        query = query.filter(WorkflowApplication.name.like(f"%{keyword}%"))

    total = query.count()
    offset = (page - 1) * page_size
    applications = query.order_by(WorkflowApplication.created_at.desc()).offset(offset).limit(page_size).all()

    return {
        "code": 200,
        "data": [
            ApplicationResponse(
                id=app.id,
                name=app.name,
                desc=app.desc,
                type=app.type,
                status=app.status,
                prologue=app.prologue,
                model_id=app.model_id,
                work_flow=app.work_flow or {},
                knowledge_setting=app.knowledge_setting or {},
                model_setting=app.model_setting or {},
                model_params_setting=app.model_params_setting or {},
                created_at=str(app.created_at),
                updated_at=str(app.updated_at)
            )
            for app in applications
        ],
        "total": total
    }


@router.post("", response_model=ApplicationResponse)
def create_application(
    request: ApplicationCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建应用"""
    from app.workflow.models import WorkflowApplication

    # 初始化工作流
    work_flow = {
        "nodes": [
            {
                "id": "start",
                "type": "start",
                "x": 100,
                "y": 200,
                "properties": {"node_data": {}}
            }
        ],
        "edges": []
    }

    if request.type == "WORK_FLOW":
        work_flow["nodes"].append({
            "id": "reply-1",
            "type": "reply",
            "x": 400,
            "y": 200,
            "properties": {
                "node_data": {
                    "content": "您好，有什么可以帮您的？"
                }
            }
        })
        work_flow["edges"].append({
            "id": "e1",
            "source": "start",
            "target": "reply-1"
        })

    application = WorkflowApplication(
        tenant_id=current_user.tenant_id,
        name=request.name,
        desc=request.desc,
        type=request.type,
        prologue=request.prologue,
        model_id=request.model_id,
        work_flow=work_flow,
        knowledge_setting=request.knowledge_setting,
        model_setting=request.model_setting,
        model_params_setting=request.model_params_setting,
        status=0
    )
    db.add(application)
    db.commit()
    db.refresh(application)

    return ApplicationResponse(
        id=application.id,
        name=application.name,
        desc=application.desc,
        type=application.type,
        status=application.status,
        prologue=application.prologue,
        model_id=application.model_id,
        work_flow=application.work_flow or {},
        knowledge_setting=application.knowledge_setting or {},
        model_setting=application.model_setting or {},
        model_params_setting=application.model_params_setting or {},
        created_at=str(application.created_at),
        updated_at=str(application.updated_at)
    )


@router.get("/{app_id}", response_model=ApplicationResponse)
def get_application(
    app_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取应用详情"""
    from app.workflow.models import WorkflowApplication

    app = db.query(WorkflowApplication).filter(
        WorkflowApplication.id == app_id,
        WorkflowApplication.tenant_id == current_user.tenant_id
    ).first()

    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    return ApplicationResponse(
        id=app.id,
        name=app.name,
        desc=app.desc,
        type=app.type,
        status=app.status,
        prologue=app.prologue,
        model_id=app.model_id,
        work_flow=app.work_flow or {},
        knowledge_setting=app.knowledge_setting or {},
        model_setting=app.model_setting or {},
        model_params_setting=app.model_params_setting or {},
        created_at=str(app.created_at),
        updated_at=str(app.updated_at)
    )


@router.put("/{app_id}", response_model=ApplicationResponse)
def update_application(
    app_id: int,
    request: ApplicationUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新应用"""
    from app.workflow.models import WorkflowApplication

    app = db.query(WorkflowApplication).filter(
        WorkflowApplication.id == app_id,
        WorkflowApplication.tenant_id == current_user.tenant_id
    ).first()

    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(app, key, value)

    db.commit()
    db.refresh(app)

    return ApplicationResponse(
        id=app.id,
        name=app.name,
        desc=app.desc,
        type=app.type,
        status=app.status,
        prologue=app.prologue,
        model_id=app.model_id,
        work_flow=app.work_flow or {},
        knowledge_setting=app.knowledge_setting or {},
        model_setting=app.model_setting or {},
        model_params_setting=app.model_params_setting or {},
        created_at=str(app.created_at),
        updated_at=str(app.updated_at)
    )


@router.delete("/{app_id}")
def delete_application(
    app_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除应用"""
    from app.workflow.models import WorkflowApplication, WorkflowChatSession, WorkflowChatMessage

    app = db.query(WorkflowApplication).filter(
        WorkflowApplication.id == app_id,
        WorkflowApplication.tenant_id == current_user.tenant_id
    ).first()

    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    # 先收集所有 session_id
    session_ids = [s.id for s in db.query(WorkflowChatSession.id).filter(
        WorkflowChatSession.application_id == app_id
    ).all()]

    # 删除关联消息
    if session_ids:
        db.query(WorkflowChatMessage).filter(
            WorkflowChatMessage.session_id.in_(session_ids)
        ).delete(synchronize_session=False)

    # 删除关联会话
    db.query(WorkflowChatSession).filter(
        WorkflowChatSession.application_id == app_id
    ).delete(synchronize_session=False)

    db.delete(app)
    db.commit()

    return {"code": 200, "message": "删除成功"}
