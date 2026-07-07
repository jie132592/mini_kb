"""
工作流对话 API
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import time

from app import get_db
from app.api.deps import get_current_user, CurrentUser
from app.workflow.schemas import ChatMessageCreate, ChatMessageResponse
from app.workflow.engine import Workflow
from app.workflow.engine.executor import WorkflowExecutor

router = APIRouter()


@router.post("", response_model=ChatMessageResponse)
def chat(
    request: ChatMessageCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """执行工作流对话"""
    from app.workflow.models import WorkflowApplication, WorkflowChatSession, WorkflowChatMessage
    from app.rag.llm import LLMModel
    from app.rag.vectorizer import EmbeddingModel
    from app.rag.store import VectorStore
    from app.rag.pipeline import RAGService
    from app.models import Document, KnowledgeBase

    # 获取应用
    app = db.query(WorkflowApplication).filter(
        WorkflowApplication.id == request.application_id,
        WorkflowApplication.tenant_id == current_user.tenant_id
    ).first()

    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    if app.status != 1:
        raise HTTPException(status_code=400, detail="应用未发布")

    # 创建会话
    session = WorkflowChatSession(
        application_id=app.id,
        tenant_id=current_user.tenant_id,
        user_id=current_user.user_id
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # 创建用户消息
    user_message = WorkflowChatMessage(
        session_id=session.id,
        role="user",
        content=request.message
    )
    db.add(user_message)

    # 执行工作流
    start_time = time.time()

    # 获取工作流配置
    work_flow = app.work_flow or {"nodes": [], "edges": []}
    workflow = Workflow.from_dict(work_flow)

    # 创建执行器，传入上下文
    executor = WorkflowExecutor(workflow)
    executor.context = {
        "question": request.message,
        "tenant_id": current_user.tenant_id,
        "user_id": current_user.user_id
    }

    # 设置 RAG 检索器
    rag_service = RAGService(db)
    executor.set_rag_retriever(
        lambda tenant_id, kb_id, query, top_n, similarity: rag_service.retrieve(
            tenant_id=tenant_id,
            kb_id=kb_id,
            query=query,
            top_k=top_n,
            min_score=similarity
        )
    )

    result = executor.run()

    run_time = int((time.time() - start_time) * 1000)

    # 获取回答
    answers = result.get("answers", [])
    answer = "\n\n".join(answers) if answers else "抱歉，我没有找到相关信息。"

    # 创建助手消息
    assistant_message = WorkflowChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer,
        details=result.get("details", {}),
        run_time=run_time
    )
    db.add(assistant_message)
    db.commit()

    return ChatMessageResponse(
        answer=answer,
        details=result.get("details", {}),
        run_time=run_time
    )


@router.post("/{app_id}/stream")
def chat_stream(
    app_id: int,
    request: dict,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """流式执行工作流对话"""
    from app.workflow.models import WorkflowApplication, WorkflowChatSession, WorkflowChatMessage
    from app.rag.pipeline import RAGService
    from app.rag.llm import LLMModel

    message = request.get("message", "")
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")

    app = db.query(WorkflowApplication).filter(
        WorkflowApplication.id == app_id,
        WorkflowApplication.tenant_id == current_user.tenant_id
    ).first()

    if not app:
        raise HTTPException(status_code=404, detail="应用不存在")

    if app.status != 1:
        raise HTTPException(status_code=400, detail="应用未发布")

    # 创建会话和用户消息
    session = WorkflowChatSession(
        application_id=app.id,
        tenant_id=current_user.tenant_id,
        user_id=current_user.user_id
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    user_message = WorkflowChatMessage(
        session_id=session.id,
        role="user",
        content=message
    )
    db.add(user_message)
    db.commit()

    # 解析工作流获取节点配置
    work_flow = app.work_flow or {"nodes": [], "edges": []}
    workflow = Workflow.from_dict(work_flow)

    # 创建执行器
    executor = WorkflowExecutor(workflow)
    executor.context = {
        "question": message,
        "tenant_id": current_user.tenant_id,
        "user_id": current_user.user_id
    }

    # 设置 RAG 检索器
    rag_service = RAGService(db)
    executor.set_rag_retriever(
        lambda tenant_id, kb_id, query, top_n, similarity: rag_service.retrieve(
            tenant_id=tenant_id,
            kb_id=kb_id,
            query=query,
            top_k=top_n,
            min_score=similarity
        )
    )

    # 执行工作流获取上下文（知识库检索结果等）
    start_time = time.time()
    result = executor.run()

    # 获取 LLM 节点配置
    llm_node = None
    kb_node = None
    for node in work_flow.get("nodes", []):
        nd = node.get("properties", {}).get("node_data", {})
        if node.get("type") == "llm-chat":
            llm_node = nd
        elif node.get("type") == "knowledge-search":
            kb_node = nd

    # 获取知识上下文
    knowledge_context = executor.context.get("knowledge_context", "")

    # 构建 prompt
    if llm_node:
        prompt_template = llm_node.get(
            "prompt",
            "已知信息：\n{data}\n\n问题：{question}\n\n请根据已知信息回答。"
        )
    else:
        prompt_template = "已知信息：\n{data}\n\n问题：{question}\n\n请根据已知信息回答。"

    full_prompt = prompt_template.replace("{question}", message)
    full_prompt = full_prompt.replace("{data}", knowledge_context or "无相关知识库信息")

    messages = [{"role": "user", "content": full_prompt}]
    collected_answer = ""

    # 获取 token 消耗
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    for node_id, details in result.get("details", {}).items():
        usage = details.get("node_data", {}).get("llm_usage")
        if usage:
            total_usage["prompt_tokens"] += usage.get("prompt_tokens", 0)
            total_usage["completion_tokens"] += usage.get("completion_tokens", 0)
            total_usage["total_tokens"] += usage.get("total_tokens", 0)

    run_time = int((time.time() - start_time) * 1000)

    def generate():
        nonlocal collected_answer

        # 调用 LLM 流式输出
        generator, _ = LLMModel.chat_stream(messages)
        if generator:
            for chunk in generator:
                collected_answer += chunk
                yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
        else:
            yield f"data: {json.dumps({'content': '抱歉，AI 服务暂时不可用。'}, ensure_ascii=False)}\n\n"

        # 发送完成消息
        yield f"data: {json.dumps({'done': True, 'usage': total_usage, 'run_time': run_time}, ensure_ascii=False)}\n\n"

        # 保存助手消息
        response_details = {
            "run_time": run_time,
            "token_usage": total_usage,
            "node_details": result.get("details", {})
        }
        assistant_message = WorkflowChatMessage(
            session_id=session.id,
            role="assistant",
            content=collected_answer,
            details=json.dumps(response_details),
            run_time=run_time
        )
        db.add(assistant_message)
        db.commit()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
