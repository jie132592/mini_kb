"""
工作流节点测试脚本
"""
import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workflow.engine import Workflow, Node, Edge
from app.workflow.engine.executor import WorkflowExecutor


def test_llm_decision_node():
    """测试 LLM Decision 节点"""
    print("\n" + "=" * 60)
    print("测试 LLM Decision 节点")
    print("=" * 60)

    # 构建工作流：Start -> LLM Decision -> Reply(好) / Reply(不好)
    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="decision",
            type="llm-decision",
            x=250, y=100,
            properties={
                "node_data": {
                    "decision_prompt": "判断用户问题是否关于技术问题",
                    "default_branch": "other",
                    "reasoning_mode": "fast",
                    "branches": [
                        {
                            "id": "tech",
                            "name": "技术问题",
                            "description": "用户询问技术相关问题",
                            "condition_hint": "问题涉及代码、配置、技术概念"
                        },
                        {
                            "id": "other",
                            "name": "其他问题",
                            "description": "非技术问题",
                            "condition_hint": "问题不涉及技术"
                        }
                    ]
                }
            }
        ),
        Node(
            id="reply_tech",
            type="reply",
            x=400, y=50,
            properties={"node_data": {"content": "这是技术问题，我来帮你解答..."}}
        ),
        Node(
            id="reply_other",
            type="reply",
            x=400, y=150,
            properties={"node_data": {"content": "这个问题我不太擅长，让我帮你转接人工..."}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="decision"),
        Edge(id="e2", source="decision", target="reply_tech", branch="tech"),
        Edge(id="e3", source="decision", target="reply_other", branch="other"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    # 模拟用户问题
    test_questions = [
        "如何配置 FastAPI 的限流？",
        "今天天气怎么样？"
    ]

    for question in test_questions:
        print(f"\n测试问题: {question}")
        result = executor.run(start_data={"question": question})

        print(f"状态: {result['status']}")
        print(f"答案: {result['answers']}")

        # 检查决策详情
        decision_details = result['context'].get('branch_name', '未知')
        reasoning = result['context'].get('decision_reasoning', '')
        print(f"决策分支: {decision_details}")
        print(f"决策理由: {reasoning}")


def test_loop_node():
    """测试 Loop 节点"""
    print("\n" + "=" * 60)
    print("测试 Loop 节点")
    print("=" * 60)

    # 构建工作流：Start -> Loop -> Reply
    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="loop",
            type="loop",
            x=250, y=100,
            properties={
                "node_data": {
                    "loop_config": {
                        "type": "count",
                        "max_iterations": 3
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "循环执行完成"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="loop"),
        Edge(id="e2", source="loop", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={"question": "测试循环"})

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"上下文: {result['context']}")


def test_transform_node():
    """测试 Transform 节点"""
    print("\n" + "=" * 60)
    print("测试 Transform 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="transform",
            type="transform",
            x=250, y=100,
            properties={
                "node_data": {
                    "transforms": [
                        {
                            "type": "copy",
                            "source": "question",
                            "target": "user_question"
                        },
                        {
                            "type": "template",
                            "source": "question",
                            "target": "formatted_question",
                            "options": {
                                "template": "用户的问题是：{{value}}"
                            }
                        },
                        {
                            "type": "default",
                            "source": "optional_field",
                            "target": "field_with_default",
                            "options": {
                                "default_value": "默认值"
                            }
                        }
                    ]
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "转换完成"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="transform"),
        Edge(id="e2", source="transform", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={
        "question": "如何配置限流？",
        "optional_field": ""
    })

    print(f"状态: {result['status']}")
    print(f"转换结果: {result['context'].get('transform_result')}")


def test_original_workflow():
    """测试原有的工作流（原有节点是否正常）"""
    print("\n" + "=" * 60)
    print("测试原有工作流（Start -> LLM Chat -> Reply）")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="llm_chat",
            type="llm-chat",
            x=250, y=100,
            properties={
                "node_data": {
                    "prompt": "你是一个助手，用户问：{question}"
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "回答完成"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="llm_chat"),
        Edge(id="e2", source="llm_chat", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={"question": "你好"})

    print(f"状态: {result['status']}")
    print(f"答案数量: {len(result['answers'])}")
    if result['answers']:
        print(f"最后一个答案: {result['answers'][-1][:100]}...")


if __name__ == "__main__":
    print("开始测试工作流节点...")

    # 测试原有功能
    test_original_workflow()

    # 测试新节点
    test_llm_decision_node()
    test_loop_node()
    test_transform_node()

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)
