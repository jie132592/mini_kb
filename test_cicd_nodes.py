"""
CI/CD 测试节点测试
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workflow.engine import Workflow, Node, Edge
from app.workflow.engine.executor import WorkflowExecutor


def test_test_generator():
    """测试测试用例生成"""
    print("\n" + "=" * 60)
    print("测试 Test Generator 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="generator",
            type="test-generator",
            x=250, y=100,
            properties={
                "node_data": {
                    "test_config": {
                        "target_type": "workflow",
                        "target_content": {
                            "name": "客服工作流",
                            "nodes": [
                                {"type": "start"},
                                {"type": "llm-chat"},
                                {"type": "condition"},
                                {"type": "knowledge-search"},
                                {"type": "reply"}
                            ]
                        },
                        "output_field": "test_cases",
                        "max_cases": 20
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "生成了 {test_cases_count} 个测试用例"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="generator"),
        Edge(id="e2", source="generator", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={"question": "测试"})

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"生成用例数: {result['context'].get('test_cases_count')}")
    test_cases = result['context'].get('test_cases', [])
    if test_cases:
        print(f"用例列表:")
        for tc in test_cases[:3]:
            print(f"  - {tc.get('name')} ({tc.get('type')}, {tc.get('priority')})")


def test_test_executor():
    """测试测试执行"""
    print("\n" + "=" * 60)
    print("测试 Test Executor 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="generator",
            type="test-generator",
            x=200, y=100,
            properties={
                "node_data": {
                    "test_config": {
                        "target_type": "workflow",
                        "target_content": {"name": "测试工作流", "nodes": [{"type": "start"}, {"type": "reply"}]},
                        "output_field": "test_cases"
                    }
                }
            }
        ),
        Node(
            id="executor",
            type="test-executor",
            x=350, y=100,
            properties={
                "node_data": {
                    "executor_config": {
                        "test_cases_field": "test_cases",
                        "output_field": "test_results",
                        "exec_mode": "mock"
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=500, y=100,
            properties={"node_data": {"content": "执行完成：通过 {test_results_passed}，失败 {test_results_failed}"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="generator"),
        Edge(id="e2", source="generator", target="executor"),
        Edge(id="e3", source="executor", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={"question": "测试"})

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"通过: {result['context'].get('test_results_passed')}")
    print(f"失败: {result['context'].get('test_results_failed')}")
    print(f"通过率: {result['context'].get('test_results_pass_rate')}")


def test_test_analyzer():
    """测试测试分析"""
    print("\n" + "=" * 60)
    print("测试 Test Analyzer 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="analyzer",
            type="test-analyzer",
            x=250, y=100,
            properties={
                "node_data": {
                    "analyzer_config": {
                        "test_results_field": "test_results",
                        "output_field": "analysis_result",
                        "use_llm_analysis": False  # 测试时关闭 LLM 分析
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "分析结果：{analysis_result_summary}"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="analyzer"),
        Edge(id="e2", source="analyzer", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    # 模拟测试结果
    result = executor.run(start_data={
        "test_results": [
            {"name": "测试1", "status": "passed", "type": "functional", "priority": "high"},
            {"name": "测试2", "status": "failed", "type": "functional", "priority": "high", "error": "connection timeout", "actual": {"status": 500}},
            {"name": "测试3", "status": "passed", "type": "edge_case", "priority": "medium"},
            {"name": "测试4", "status": "failed", "type": "error", "priority": "high", "error": "connection refused", "actual": {"status": 500}},
            {"name": "测试5", "status": "skipped", "type": "functional", "priority": "low"},
        ]
    })

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    analysis = result['context'].get('analysis_result', {})
    print(f"总测试数: {analysis.get('total')}")
    print(f"通过: {analysis.get('passed')}")
    print(f"失败: {analysis.get('failed')}")
    print(f"通过率: {analysis.get('pass_rate')}")
    print(f"严重程度: {analysis.get('severity')}")
    print(f"失败模式: {analysis.get('patterns')}")
    print(f"建议: {analysis.get('suggestions')}")


def test_full_cicd_pipeline():
    """完整 CI/CD 测试流程"""
    print("\n" + "=" * 60)
    print("测试完整 CI/CD 流程：生成 -> 执行 -> 分析 -> 报告")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="generator",
            type="test-generator",
            x=180, y=100,
            properties={
                "node_data": {
                    "test_config": {
                        "target_type": "workflow",
                        "target_content": {"name": "RAG工作流", "nodes": [{"type": "start"}, {"type": "knowledge-search"}, {"type": "llm-chat"}, {"type": "reply"}]},
                        "output_field": "test_cases"
                    }
                }
            }
        ),
        Node(
            id="executor",
            type="test-executor",
            x=280, y=100,
            properties={
                "node_data": {
                    "executor_config": {
                        "test_cases_field": "test_cases",
                        "output_field": "test_results",
                        "exec_mode": "mock"
                    }
                }
            }
        ),
        Node(
            id="analyzer",
            type="test-analyzer",
            x=380, y=100,
            properties={
                "node_data": {
                    "analyzer_config": {
                        "test_results_field": "test_results",
                        "output_field": "analysis_result",
                        "use_llm_analysis": False
                    }
                }
            }
        ),
        Node(
            id="reporter",
            type="test-reporter",
            x=480, y=100,
            properties={
                "node_data": {
                    "reporter_config": {
                        "test_results_field": "test_results",
                        "analysis_field": "analysis_result",
                        "output_field": "test_report",
                        "format": "json",
                        "output_dir": "/tmp/test_reports"
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=580, y=100,
            properties={"node_data": {"content": "CI/CD 测试完成！通过率 {test_results_pass_rate}，报告已生成"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="generator"),
        Edge(id="e2", source="generator", target="executor"),
        Edge(id="e3", source="executor", target="analyzer"),
        Edge(id="e4", source="analyzer", target="reporter"),
        Edge(id="e5", source="reporter", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={"question": "测试"})

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"通过率: {result['context'].get('test_results_pass_rate')}")
    print(f"报告路径: {result['context'].get('report_path')}")


if __name__ == "__main__":
    print("开始测试 CI/CD 节点...")

    test_test_generator()
    test_test_executor()
    test_test_analyzer()
    test_full_cicd_pipeline()

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)
