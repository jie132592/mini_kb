"""
数据处理节点测试
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workflow.engine import Workflow, Node, Edge
from app.workflow.engine.executor import WorkflowExecutor


def test_data_fetch_context():
    """测试数据采集节点（从上下文获取）"""
    print("\n" + "=" * 60)
    print("测试 Data Fetch 节点（从上下文获取）")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="fetch",
            type="data-fetch",
            x=250, y=100,
            properties={
                "node_data": {
                    "fetch_config": {
                        "source_type": "context",
                        "source_config": {"source_key": "raw_data"},
                        "output_field": "fetched_data"
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "采集完成，共 {fetched_data_count} 条数据"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="fetch"),
        Edge(id="e2", source="fetch", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={
        "raw_data": [
            {"id": 1, "name": "张三", "email": "zhangsan@example.com"},
            {"id": 2, "name": "李四", "email": "lisi@example.com"},
            {"id": 3, "name": "王五", "email": "wangwu@example.com"},
        ]
    })

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"采集数据量: {result['context'].get('fetched_data_count')}")


def test_data_clean():
    """测试数据清洗节点"""
    print("\n" + "=" * 60)
    print("测试 Data Clean 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="clean",
            type="data-clean",
            x=250, y=100,
            properties={
                "node_data": {
                    "clean_config": {
                        "input_field": "raw_data",
                        "output_field": "cleaned_data",
                        "operations": [
                            {"type": "dedup", "config": {"key_fields": ["email"]}},
                            {"type": "format_field", "config": {"field": "name", "format_type": "trim"}},
                        ]
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "清洗完成，原始 {raw_data_count} 条，清洗后 {cleaned_data_count} 条"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="clean"),
        Edge(id="e2", source="clean", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    # 有重复数据
    result = executor.run(start_data={
        "raw_data": [
            {"id": 1, "name": "张三  ", "email": "zhangsan@example.com"},
            {"id": 2, "name": "李四", "email": "lisi@example.com"},
            {"id": 3, "name": "张三", "email": "zhangsan@example.com"},  # 重复
            {"id": 4, "name": "王五", "email": "wangwu@example.com"},
        ]
    })

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"清洗后数量: {result['context'].get('cleaned_data_count')}")
    print(f"移除数量: {result['context'].get('cleaned_data_removed')}")


def test_data_validate():
    """测试数据质检节点"""
    print("\n" + "=" * 60)
    print("测试 Data Validate 节点")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="validate",
            type="data-validate",
            x=250, y=100,
            properties={
                "node_data": {
                    "validate_config": {
                        "input_field": "test_data",
                        "output_field": "valid_data",
                        "strict_mode": False,
                        "rules": [
                            {"type": "required", "config": {"fields": ["name", "email"]}},
                            {"type": "type", "config": {"field": "age", "expected_type": "number"}},
                            {"type": "range", "config": {"field": "age", "min": 0, "max": 150}},
                        ]
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=400, y=100,
            properties={"node_data": {"content": "质检完成，通过 {valid_data_passed} 条，失败 {valid_data_failed} 条"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="validate"),
        Edge(id="e2", source="validate", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={
        "test_data": [
            {"name": "张三", "email": "zhangsan@example.com", "age": 25},
            {"name": "李四", "email": "", "age": 30},  # email 为空
            {"name": "王五", "email": "wangwu@example.com", "age": -5},  # age 超出范围
            {"name": "赵六", "email": "zhaoliu@example.com", "age": 28},
        ]
    })

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"通过: {result['context'].get('valid_data_passed')}")
    print(f"失败: {result['context'].get('valid_data_failed')}")


def test_data_pipeline():
    """测试完整数据管线"""
    print("\n" + "=" * 60)
    print("测试完整数据管线：采集 -> 清洗 -> 质检 -> 分发")
    print("=" * 60)

    nodes = [
        Node(id="start", type="start", x=100, y=100, properties={"node_data": {}}),
        Node(
            id="fetch",
            type="data-fetch",
            x=200, y=100,
            properties={
                "node_data": {
                    "fetch_config": {
                        "source_type": "context",
                        "source_config": {"source_key": "raw_data"},
                        "output_field": "fetched_data"
                    }
                }
            }
        ),
        Node(
            id="clean",
            type="data-clean",
            x=320, y=100,
            properties={
                "node_data": {
                    "clean_config": {
                        "input_field": "fetched_data",
                        "output_field": "cleaned_data",
                        "operations": [
                            {"type": "dedup", "config": {"key_fields": ["email"]}},
                        ]
                    }
                }
            }
        ),
        Node(
            id="validate",
            type="data-validate",
            x=440, y=100,
            properties={
                "node_data": {
                    "validate_config": {
                        "input_field": "cleaned_data",
                        "output_field": "valid_data",
                        "strict_mode": False,
                        "rules": [
                            {"type": "required", "config": {"fields": ["name", "email"]}},
                        ]
                    }
                }
            }
        ),
        Node(
            id="deliver",
            type="data-deliver",
            x=560, y=100,
            properties={
                "node_data": {
                    "deliver_config": {
                        "input_field": "valid_data",
                        "target_type": "context",
                        "context_config": {"target_key": "final_result"}
                    }
                }
            }
        ),
        Node(
            id="reply",
            type="reply",
            x=680, y=100,
            properties={"node_data": {"content": "数据管线完成！原始 {fetched_data_count} 条 -> 清洗 {cleaned_data_count} 条 -> 有效 {valid_data_count} 条"}}
        ),
    ]

    edges = [
        Edge(id="e1", source="start", target="fetch"),
        Edge(id="e2", source="fetch", target="clean"),
        Edge(id="e3", source="clean", target="validate"),
        Edge(id="e4", source="validate", target="deliver"),
        Edge(id="e5", source="deliver", target="reply"),
    ]

    workflow = Workflow(nodes=nodes, edges=edges)
    executor = WorkflowExecutor(workflow)

    result = executor.run(start_data={
        "raw_data": [
            {"name": "张三", "email": "zhangsan@example.com"},
            {"name": "李四", "email": "lisi@example.com"},
            {"name": "张三", "email": "zhangsan@example.com"},  # 重复
            {"name": "", "email": "invalid@example.com"},  # name 为空
            {"name": "王五", "email": "wangwu@example.com"},
        ]
    })

    print(f"状态: {result['status']}")
    print(f"答案: {result['answers']}")
    print(f"采集: {result['context'].get('fetched_data_count')}")
    print(f"清洗后: {result['context'].get('cleaned_data_count')}")
    print(f"有效数据: {len(result['context'].get('final_result', []))}")


if __name__ == "__main__":
    print("开始测试数据处理节点...")

    test_data_fetch_context()
    test_data_clean()
    test_data_validate()
    test_data_pipeline()

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60)
