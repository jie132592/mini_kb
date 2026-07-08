"""
工作流引擎
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class Node:
    """工作流节点"""
    id: str
    type: str
    x: int = 0
    y: int = 0
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Edge:
    """工作流边"""
    id: str
    source: str
    target: str
    sourceAnchor: str = "bottom"
    targetAnchor: str = "top"
    branch: str = ""  # 属于哪个分支，condition 节点连线时标记


class Workflow:
    """工作流"""

    def __init__(self, nodes: List[Node], edges: List[Edge]):
        self.nodes = nodes
        self.edges = edges
        self.node_map: Dict[str, Node] = {n.id: n for n in nodes}
        self.context: Dict[str, Any] = {}  # 全局上下文
        self._build_adjacency()

    def _build_adjacency(self):
        """构建邻接表"""
        self.next_map: Dict[str, List[Edge]] = {}  # node_id -> [edges]
        self.prev_map: Dict[str, List[Edge]] = {}  # node_id -> [edges]

        for edge in self.edges:
            if edge.source not in self.next_map:
                self.next_map[edge.source] = []
            self.next_map[edge.source].append(edge)

            if edge.target not in self.prev_map:
                self.prev_map[edge.target] = []
            self.prev_map[edge.target].append(edge)

    def get_node(self, node_id: str) -> Optional[Node]:
        return self.node_map.get(node_id)

    def get_next_nodes(self, node_id: str, branch: str = None) -> List[Node]:
        edges = self.next_map.get(node_id, [])
        if branch:
            filtered = [e for e in edges if e.branch == branch]
            if not filtered:
                filtered = [e for e in edges if e.branch == ""]
            edges = filtered
        return [self.node_map[e.target] for e in edges if e.target in self.node_map]

    def get_start_node(self) -> Optional[Node]:
        """获取开始节点"""
        for node in self.nodes:
            if node.type == "start":
                return node
        return None

    @staticmethod
    def from_dict(data: Dict) -> "Workflow":
        """从字典创建工作流"""
        nodes = [Node(**n) for n in data.get("nodes", [])]
        edges = [Edge(**e) for e in data.get("edges", [])]
        return Workflow(nodes, edges)
