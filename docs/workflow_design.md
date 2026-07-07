# Mini KB 工作流编排模块设计

## 1. 概述

参考 MaxKB 的工作流编排系统，为 mini_kb 设计一个精简版工作流模块。

## 2. 核心概念

### 2.1 工作流组成
- **Nodes（节点）**: 工作流中的处理单元
- **Edges（边）**: 节点之间的连接关系
- **Properties（属性）**: 每个节点的具体配置

### 2.2 支持的节点类型
| 节点类型 | 说明 |
|---------|------|
| start | 开始节点（每个工作流有且仅有一个） |
| llm-chat | AI 对话节点 |
| condition | 条件分支节点 |
| reply | 直接回复节点 |
| knowledge-search | 知识库搜索节点 |

### 2.3 工作流模式
- APPLICATION: 应用对话模式
- KNOWLEDGE: 知识库问答模式

## 3. 数据模型

### 3.1 Application 表
```python
class Application(BaseModel):
    name: str                    # 应用名称
    desc: str                    # 描述
    type: str                    # SIMPLE / WORK_FLOW
    work_flow: JSON              # 工作流配置 {nodes: [], edges: []}
    model_id: int                # LLM 模型 ID
    status: int                  # 1=已发布, 0=未发布
```

### 3.2 ChatSession / ChatMessage
沿用现有的 chat 模型

## 4. 工作流执行引擎

### 4.1 核心类
- `Workflow`:管理工作流节点和边的关系
- `INode`: 节点抽象接口
- `NodeResult`: 节点执行结果

### 4.2 执行流程
1. 根据 start 节点开始执行
2. 按边顺序执行下一个节点
3. condition 节点根据条件选择分支
4. 遇到 end 节点或无后继节点时结束

## 5. API 设计

### 5.1 应用管理
- `GET /api/workflow/applications` - 获取应用列表
- `POST /api/workflow/applications` - 创建应用
- `GET /api/workflow/applications/{id}` - 获取应用详情
- `PUT /api/workflow/applications/{id}` - 更新应用
- `DELETE /api/workflow/applications/{id}` - 删除应用

### 5.2 对话执行
- `POST /api/workflow/chat` - 执行对话

## 6. 前端页面

### 6.1 页面结构
- `WorkflowList.vue` - 应用列表页
- `WorkflowEditor.vue` - 工作流编辑器

### 6.2 编辑器功能
- 节点拖拽
- 节点连线
- 属性配置面板
- 保存/发布
