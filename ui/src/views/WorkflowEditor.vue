<template>
  <div class="workflow-editor">
    <div class="header">
      <el-button @click="goBack">返回</el-button>
      <h2>{{ isEdit ? '编辑工作流' : '查看工作流' }}</h2>
      <el-button v-if="isEdit" type="primary" @click="handleSave">保存</el-button>
    </div>

    <div class="editor-container">
      <!-- 左侧节点面板 -->
      <div class="node-panel">
        <h4>节点组件</h4>
        <div class="node-list">
          <div
            v-for="node in nodeTypes"
            :key="node.type"
            class="node-item"
            draggable="true"
            @dragstart="onDragStart($event, node)"
          >
            <span class="node-icon">{{ node.icon }}</span>
            <span>{{ node.name }}</span>
          </div>
        </div>
      </div>

      <!-- 中间画布 -->
      <div
        class="canvas"
        ref="canvasRef"
        @drop="onDrop"
        @dragover.prevent
        @click="onCanvasClick"
        @mousemove="onCanvasMouseMove"
      >
        <div class="canvas-content" :style="{ transform: `scale(${zoom})` }">
          <!-- 绘制边 -->
          <svg class="edges-svg">
            <defs>
              <marker
                id="arrowhead"
                markerWidth="10"
                markerHeight="7"
                refX="9"
                refY="3.5"
                orient="auto"
              >
                <polygon points="0 0, 10 3.5, 0 7" fill="#666" />
              </marker>
            </defs>
            <!-- 已保存的边 -->
            <path
              v-for="edge in edges"
              :key="edge.id"
              :d="getEdgePath(edge)"
              stroke="#666"
              stroke-width="2"
              fill="none"
              marker-end="url(#arrowhead)"
              class="edge-path"
              @click.stop="onEdgeClick(edge)"
            />
            <!-- 正在连接的临时线 -->
            <path
              v-if="isConnecting && connectStartPos"
              :d="getTempEdgePath()"
              stroke="#1890ff"
              stroke-width="2"
              fill="none"
              stroke-dasharray="5,5"
            />
          </svg>

          <!-- 绘制节点 -->
          <div
            v-for="node in nodes"
            :key="node.id"
            :class="['flow-node', `node-${node.type}`, { selected: selectedNode?.id === node.id }]"
            :style="{ left: node.x + 'px', top: node.y + 'px' }"
            @click.stop="onNodeClick(node)"
            @mousedown="onNodeMouseDown($event, node)"
          >
            <div class="node-header">
              <span class="node-icon">{{ getNodeIcon(node.type) }}</span>
              <span class="node-title">{{ node.properties?.node_data?.name || getNodeName(node.type) }}</span>
            </div>
            <div class="node-body">
              <div class="node-preview">{{ getNodePreview(node) }}</div>
            </div>
            <!-- 连接点 -->
            <div v-if="node.type !== 'start'" class="node-anchor top" @click.stop="onAnchorClick(node, 'top')"></div>
            <div class="node-anchor bottom" @click.stop="onAnchorClick(node, 'bottom')"></div>
          </div>
        </div>
      </div>

      <!-- 右侧属性面板 -->
      <div class="property-panel">
        <h4>属性配置</h4>
        <template v-if="selectedNode">
          <el-form label-width="100px" size="small">
            <el-form-item label="节点 ID">
              <el-input v-model="selectedNode.id" disabled />
            </el-form-item>
            <el-form-item label="节点类型">
              <el-input :value="getNodeName(selectedNode.type)" disabled />
            </el-form-item>

            <!-- start 节点 -->
            <template v-if="selectedNode.type === 'start'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
            </template>

            <!-- reply 节点 -->
            <template v-if="selectedNode.type === 'reply'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="回复内容">
                <el-input
                  v-model="selectedNode.properties.node_data.content"
                  type="textarea"
                  :rows="4"
                  placeholder="请输入回复内容，支持变量 {question}"
                />
              </el-form-item>
            </template>

            <!-- llm-chat 节点 -->
            <template v-if="selectedNode.type === 'llm-chat'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="提示词">
                <el-input
                  v-model="selectedNode.properties.node_data.prompt"
                  type="textarea"
                  :rows="6"
                  placeholder="请输入提示词，支持变量 {question} {data}"
                />
              </el-form-item>
              <el-form-item label="温度">
                <el-slider v-model="selectedNode.properties.node_data.temperature" :min="0" :max="1" :step="0.1" show-input />
              </el-form-item>
            </template>

            <!-- knowledge-search 节点 -->
            <template v-if="selectedNode.type === 'knowledge-search'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="知识库">
                <el-select v-model="selectedNode.properties.node_data.kb_id" placeholder="默认知识库" clearable>
                  <el-option
                    v-for="kb in knowledgeBases"
                    :key="kb.id"
                    :label="kb.name"
                    :value="kb.id"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="返回数量">
                <el-input-number v-model="selectedNode.properties.node_data.top_n" :min="1" :max="10" />
              </el-form-item>
              <el-form-item label="相似度">
                <el-slider v-model="selectedNode.properties.node_data.similarity" :min="0" :max="1" :step="0.1" />
              </el-form-item>
              <el-form-item label="分支知识库">
                <div class="branch-kb-mapping">
                  <div v-for="(mapping, index) in selectedNode.properties.node_data.branch_kb_mapping || []" :key="index" class="mapping-row">
                    <el-select v-model="mapping.branch" placeholder="分支" style="width: 120px" clearable>
                      <el-option
                        v-for="branch in getAllBranches()"
                        :key="branch"
                        :label="branch"
                        :value="branch"
                      />
                    </el-select>
                    <el-select v-model="mapping.kb_id" placeholder="知识库" clearable style="width: 120px">
                      <el-option
                        v-for="kb in knowledgeBases"
                        :key="kb.id"
                        :label="kb.name"
                        :value="kb.id"
                      />
                    </el-select>
                    <el-button type="danger" size="small" link @click="removeBranchKbMapping(index)">×</el-button>
                  </div>
                  <el-button size="small" @click="addBranchKbMapping">+ 添加分支知识库映射</el-button>
                </div>
              </el-form-item>
            </template>

            <!-- condition 节点 -->
            <template v-if="selectedNode.type === 'condition'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="条件类型">
                <el-select v-model="selectedNode.properties.node_data.condition_type">
                  <el-option label="并且 (AND)" value="and" />
                  <el-option label="或者 (OR)" value="or" />
                </el-select>
              </el-form-item>

              <!-- 分支配置 -->
              <el-form-item label="分支">
                <div class="branches-config">
                  <div v-for="(branch, index) in selectedNode.properties.node_data.branches" :key="index" class="branch-item">
                    <div class="branch-header">
                      <span>分支 {{ index + 1 }}</span>
                      <el-button type="danger" size="small" link @click="removeBranch(index)">删除</el-button>
                    </div>
                    <el-form-item label="名称">
                      <el-input v-model="branch.name" placeholder="分支名称" />
                    </el-form-item>
                    <div class="condition-list">
                      <div class="condition-label">条件：</div>
                      <div v-for="(cond, cIdx) in branch.conditions" :key="cIdx" class="condition-row">
                        <el-select v-model="cond.field" placeholder="字段" style="width: 120px">
                          <el-option label="问题" value="question" />
                          <el-option label="知识上下文" value="knowledge_context" />
                          <el-option label="LLM回答" value="llm_answer" />
                        </el-select>
                        <el-select v-model="cond.operator" placeholder="操作符" style="width: 130px">
                          <el-option label="包含" value="contains" />
                          <el-option label="不包含" value="not_contains" />
                          <el-option label="等于" value="eq" />
                          <el-option label="不等于" value="ne" />
                          <el-option label="为空" value="is_empty" />
                          <el-option label="不为空" value="is_not_empty" />
                        </el-select>
                        <el-input v-model="cond.value" placeholder="值" style="width: 150px" />
                        <el-button type="danger" size="small" link @click="removeCondition(index, cIdx)">×</el-button>
                      </div>
                      <el-button size="small" @click="addCondition(index)">+ 添加条件</el-button>
                    </div>
                  </div>
                  <el-button size="small" @click="addBranch">+ 添加分支</el-button>
                </div>
              </el-form-item>
            </template>

            <!-- data-fetch 节点 -->
            <template v-if="selectedNode.type === 'data-fetch'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="数据源类型">
                <el-select v-model="selectedNode.properties.node_data.fetch_config.source_type" style="width: 100%">
                  <el-option label="从上下文获取" value="context" />
                  <el-option label="HTTP API" value="api" />
                  <el-option label="数据库" value="db" />
                  <el-option label="文件" value="file" />
                </el-select>
              </el-form-item>

              <!-- 上下文数据源 -->
              <template v-if="selectedNode.properties.node_data.fetch_config.source_type === 'context'">
                <el-form-item label="数据键名">
                  <el-input v-model="selectedNode.properties.node_data.fetch_config.source_config.source_key" placeholder="如：raw_data" />
                </el-form-item>
              </template>

              <!-- API 数据源 -->
              <template v-if="selectedNode.properties.node_data.fetch_config.source_type === 'api'">
                <el-form-item label="URL">
                  <el-input v-model="selectedNode.properties.node_data.fetch_config.source_config.url" placeholder="https://api.example.com/data" />
                </el-form-item>
                <el-form-item label="方法">
                  <el-select v-model="selectedNode.properties.node_data.fetch_config.source_config.method" style="width: 100%">
                    <el-option label="GET" value="GET" />
                    <el-option label="POST" value="POST" />
                  </el-select>
                </el-form-item>
                <el-form-item label="请求头 (JSON)">
                  <el-input
                    v-model="selectedNode.properties.node_data.fetch_config.source_config.headers"
                    type="textarea"
                    :rows="2"
                    placeholder='{"Authorization": "Bearer xxx"}'
                  />
                </el-form-item>
                <el-form-item label="超时(秒)">
                  <el-input-number v-model="selectedNode.properties.node_data.fetch_config.source_config.timeout" :min="5" :max="120" />
                </el-form-item>
              </template>

              <!-- 文件数据源 -->
              <template v-if="selectedNode.properties.node_data.fetch_config.source_type === 'file'">
                <el-form-item label="文件路径">
                  <el-input v-model="selectedNode.properties.node_data.fetch_config.source_config.file_path" placeholder="/path/to/file.json" />
                </el-form-item>
                <el-form-item label="文件类型">
                  <el-select v-model="selectedNode.properties.node_data.fetch_config.source_config.file_type" style="width: 100%">
                    <el-option label="JSON" value="json" />
                    <el-option label="CSV" value="csv" />
                    <el-option label="TXT" value="txt" />
                  </el-select>
                </el-form-item>
              </template>

              <el-form-item label="输出字段名">
                <el-input v-model="selectedNode.properties.node_data.fetch_config.output_field" placeholder="fetched_data" />
              </el-form-item>
            </template>

            <!-- data-clean 节点 -->
            <template v-if="selectedNode.type === 'data-clean'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="输入字段">
                <el-input v-model="selectedNode.properties.node_data.clean_config.input_field" placeholder="fetched_data" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.clean_config.output_field" placeholder="cleaned_data" />
              </el-form-item>

              <el-form-item label="清洗操作">
                <div class="operations-list">
                  <div v-for="(op, index) in selectedNode.properties.node_data.clean_config.operations" :key="index" class="op-item">
                    <el-select v-model="op.type" placeholder="操作类型" style="width: 130px" @change="onCleanOpTypeChange(op)">
                      <el-option label="去重" value="dedup" />
                      <el-option label="过滤空值" value="filter_empty" />
                      <el-option label="格式化字段" value="format_field" />
                      <el-option label="移除字段" value="remove_field" />
                      <el-option label="重命名字段" value="rename_field" />
                      <el-option label="条件过滤" value="filter_condition" />
                      <el-option label="正则替换" value="regex_replace" />
                    </el-select>

                    <!-- 去重配置 -->
                    <template v-if="op.type === 'dedup'">
                      <el-input v-model="op.config.key_fields_str" placeholder="去重字段，逗号分隔" style="width: 150px" @blur="op.config.key_fields = op.config.key_fields_str?.split(',').filter(f => f.trim())" />
                    </template>

                    <!-- 格式化配置 -->
                    <template v-if="op.type === 'format_field'">
                      <el-input v-model="op.config.field" placeholder="字段名" style="width: 100px" />
                      <el-select v-model="op.config.format_type" style="width: 100px">
                        <el-option label="去空格" value="trim" />
                        <el-option label="小写" value="lower" />
                        <el-option label="大写" value="upper" />
                        <el-option label="首字母大写" value="capitalize" />
                      </el-select>
                    </template>

                    <!-- 移除字段配置 -->
                    <template v-if="op.type === 'remove_field'">
                      <el-input v-model="op.config.fields_str" placeholder="字段名，逗号分隔" style="width: 150px" @blur="op.config.fields = op.config.fields_str?.split(',').filter(f => f.trim())" />
                    </template>

                    <!-- 重命名配置 -->
                    <template v-if="op.type === 'rename_field'">
                      <el-input v-model="op.config.mapping_str" placeholder="旧字段:新字段" style="width: 150px" @blur="parseRenameMapping(op.config)" />
                    </template>

                    <!-- 条件过滤配置 -->
                    <template v-if="op.type === 'filter_condition'">
                      <el-input v-model="op.config.field" placeholder="字段" style="width: 80px" />
                      <el-select v-model="op.config.operator" style="width: 80px">
                        <el-option label="等于" value="eq" />
                        <el-option label="不等于" value="ne" />
                        <el-option label="包含" value="contains" />
                      </el-select>
                      <el-input v-model="op.config.value" placeholder="值" style="width: 100px" />
                    </template>

                    <!-- 正则替换配置 -->
                    <template v-if="op.type === 'regex_replace'">
                      <el-input v-model="op.config.field" placeholder="字段" style="width: 80px" />
                      <el-input v-model="op.config.pattern" placeholder="正则" style="width: 100px" />
                      <el-input v-model="op.config.replacement" placeholder="替换" style="width: 80px" />
                    </template>

                    <el-button type="danger" size="small" link @click="removeCleanOp(index)">×</el-button>
                  </div>
                  <el-button size="small" @click="addCleanOp">+ 添加操作</el-button>
                </div>
              </el-form-item>
            </template>

            <!-- data-validate 节点 -->
            <template v-if="selectedNode.type === 'data-validate'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="输入字段">
                <el-input v-model="selectedNode.properties.node_data.validate_config.input_field" placeholder="cleaned_data" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.validate_config.output_field" placeholder="valid_data" />
              </el-form-item>
              <el-form-item label="严格模式">
                <el-switch v-model="selectedNode.properties.node_data.validate_config.strict_mode" />
                <span style="margin-left: 10px; color: #999">开启后，有失败数据则不输出</span>
              </el-form-item>

              <el-form-item label="校验规则">
                <div class="rules-list">
                  <div v-for="(rule, index) in selectedNode.properties.node_data.validate_config.rules" :key="index" class="rule-item">
                    <el-select v-model="rule.type" placeholder="规则类型" style="width: 120px" @change="onValidateRuleTypeChange(rule)">
                      <el-option label="必填检查" value="required" />
                      <el-option label="类型检查" value="type" />
                      <el-option label="范围检查" value="range" />
                      <el-option label="正则匹配" value="pattern" />
                      <el-option label="唯一性" value="unique" />
                    </el-select>

                    <!-- 必填规则 -->
                    <template v-if="rule.type === 'required'">
                      <el-input v-model="rule.config.fields_str" placeholder="字段，逗号分隔" style="width: 150px" @blur="rule.config.fields = rule.config.fields_str?.split(',').filter(f => f.trim())" />
                    </template>

                    <!-- 类型规则 -->
                    <template v-if="rule.type === 'type'">
                      <el-input v-model="rule.config.field" placeholder="字段" style="width: 100px" />
                      <el-select v-model="rule.config.expected_type" style="width: 100px">
                        <el-option label="字符串" value="string" />
                        <el-option label="数字" value="number" />
                        <el-option label="布尔值" value="boolean" />
                        <el-option label="日期" value="date" />
                      </el-select>
                    </template>

                    <!-- 范围规则 -->
                    <template v-if="rule.type === 'range'">
                      <el-input v-model="rule.config.field" placeholder="字段" style="width: 80px" />
                      <el-input-number v-model="rule.config.min" placeholder="最小值" :controls="false" style="width: 70px" />
                      <span>~</span>
                      <el-input-number v-model="rule.config.max" placeholder="最大值" :controls="false" style="width: 70px" />
                    </template>

                    <!-- 正则规则 -->
                    <template v-if="rule.type === 'pattern'">
                      <el-input v-model="rule.config.field" placeholder="字段" style="width: 80px" />
                      <el-input v-model="rule.config.pattern" placeholder="正则表达式" style="width: 150px" />
                    </template>

                    <!-- 唯一性规则 -->
                    <template v-if="rule.type === 'unique'">
                      <el-input v-model="rule.config.fields_str" placeholder="字段，逗号分隔" style="width: 150px" @blur="rule.config.fields = rule.config.fields_str?.split(',').filter(f => f.trim())" />
                    </template>

                    <el-button type="danger" size="small" link @click="removeValidateRule(index)">×</el-button>
                  </div>
                  <el-button size="small" @click="addValidateRule">+ 添加规则</el-button>
                </div>
              </el-form-item>
            </template>

            <!-- data-deliver 节点 -->
            <template v-if="selectedNode.type === 'data-deliver'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="输入字段">
                <el-input v-model="selectedNode.properties.node_data.deliver_config.input_field" placeholder="valid_data" />
              </el-form-item>
              <el-form-item label="分发目标">
                <el-select v-model="selectedNode.properties.node_data.deliver_config.target_type" style="width: 100%">
                  <el-option label="HTTP API" value="api" />
                  <el-option label="数据库" value="db" />
                  <el-option label="文件" value="file" />
                  <el-option label="上下文" value="context" />
                </el-select>
              </el-form-item>

              <!-- API 分发 -->
              <template v-if="selectedNode.properties.node_data.deliver_config.target_type === 'api'">
                <el-form-item label="URL">
                  <el-input v-model="selectedNode.properties.node_data.deliver_config.api_config.url" placeholder="https://api.example.com/insert" />
                </el-form-item>
                <el-form-item label="方法">
                  <el-select v-model="selectedNode.properties.node_data.deliver_config.api_config.method" style="width: 100%">
                    <el-option label="POST" value="POST" />
                    <el-option label="PUT" value="PUT" />
                  </el-select>
                </el-form-item>
                <el-form-item label="批量模式">
                  <el-select v-model="selectedNode.properties.node_data.deliver_config.api_config.batch_mode" style="width: 100%">
                    <el-option label="逐条发送" value="single" />
                    <el-option label="一次性发送" value="all" />
                  </el-select>
                </el-form-item>
              </template>

              <!-- 文件分发 -->
              <template v-if="selectedNode.properties.node_data.deliver_config.target_type === 'file'">
                <el-form-item label="文件路径">
                  <el-input v-model="selectedNode.properties.node_data.deliver_config.file_config.file_path" placeholder="/path/to/output.json" />
                </el-form-item>
                <el-form-item label="文件类型">
                  <el-select v-model="selectedNode.properties.node_data.deliver_config.file_config.file_type" style="width: 100%">
                    <el-option label="JSON" value="json" />
                    <el-option label="CSV" value="csv" />
                  </el-select>
                </el-form-item>
                <el-form-item label="写入模式">
                  <el-select v-model="selectedNode.properties.node_data.deliver_config.file_config.mode" style="width: 100%">
                    <el-option label="覆盖" value="overwrite" />
                    <el-option label="追加" value="append" />
                  </el-select>
                </el-form-item>
              </template>

              <!-- 上下文分发 -->
              <template v-if="selectedNode.properties.node_data.deliver_config.target_type === 'context'">
                <el-form-item label="目标键名">
                  <el-input v-model="selectedNode.properties.node_data.deliver_config.context_config.target_key" placeholder="final_result" />
                </el-form-item>
              </template>
            </template>

            <!-- test-generator 节点 -->
            <template v-if="selectedNode.type === 'test-generator'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="生成类型">
                <el-select v-model="selectedNode.properties.node_data.test_config.target_type" style="width: 100%">
                  <el-option label="基于工作流" value="workflow" />
                  <el-option label="基于 API" value="api" />
                  <el-option label="自然语言描述" value="llm" />
                </el-select>
              </el-form-item>

              <template v-if="selectedNode.properties.node_data.test_config.target_type === 'workflow'">
                <el-form-item label="工作流名称">
                  <el-input v-model="selectedNode.properties.node_data.test_config.target_content.name" placeholder="工作流名称" />
                </el-form-item>
                <el-form-item label="节点类型">
                  <el-input v-model="selectedNode.properties.node_data.test_config.target_content.nodes_str" placeholder="用逗号分隔，如：start,llm-chat,reply" @blur="parseNodesStr" />
                </el-form-item>
              </template>

              <template v-if="selectedNode.properties.node_data.test_config.target_type === 'llm'">
                <el-form-item label="描述文本">
                  <el-input v-model="selectedNode.properties.node_data.test_config.target_content.text" type="textarea" :rows="3" placeholder="描述需要测试的功能" />
                </el-form-item>
              </template>

              <el-form-item label="最大用例数">
                <el-input-number v-model="selectedNode.properties.node_data.test_config.max_cases" :min="1" :max="50" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.test_config.output_field" placeholder="test_cases" />
              </el-form-item>
            </template>

            <!-- test-executor 节点 -->
            <template v-if="selectedNode.type === 'test-executor'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="测试用例字段">
                <el-input v-model="selectedNode.properties.node_data.executor_config.test_cases_field" placeholder="test_cases" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.executor_config.output_field" placeholder="test_results" />
              </el-form-item>
              <el-form-item label="执行模式">
                <el-select v-model="selectedNode.properties.node_data.executor_config.exec_mode" style="width: 100%">
                  <el-option label="模拟执行" value="mock" />
                  <el-option label="真实执行" value="real" />
                  <el-option label="工作流执行" value="workflow" />
                </el-select>
              </el-form-item>
              <el-form-item label="优先级过滤">
                <el-checkbox-group v-model="selectedNode.properties.node_data.executor_config.priority_filter">
                  <el-checkbox label="high" />
                  <el-checkbox label="medium" />
                  <el-checkbox label="low" />
                </el-checkbox-group>
              </el-form-item>
            </template>

            <!-- test-analyzer 节点 -->
            <template v-if="selectedNode.type === 'test-analyzer'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="测试结果字段">
                <el-input v-model="selectedNode.properties.node_data.analyzer_config.test_results_field" placeholder="test_results" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.analyzer_config.output_field" placeholder="analysis_result" />
              </el-form-item>
              <el-form-item label="启用 LLM 分析">
                <el-switch v-model="selectedNode.properties.node_data.analyzer_config.use_llm_analysis" />
              </el-form-item>
            </template>

            <!-- test-reporter 节点 -->
            <template v-if="selectedNode.type === 'test-reporter'">
              <el-form-item label="名称">
                <el-input v-model="selectedNode.properties.node_data.name" placeholder="节点名称" />
              </el-form-item>
              <el-form-item label="测试结果字段">
                <el-input v-model="selectedNode.properties.node_data.reporter_config.test_results_field" placeholder="test_results" />
              </el-form-item>
              <el-form-item label="分析结果字段">
                <el-input v-model="selectedNode.properties.node_data.reporter_config.analysis_field" placeholder="analysis_result" />
              </el-form-item>
              <el-form-item label="报告格式">
                <el-select v-model="selectedNode.properties.node_data.reporter_config.format" style="width: 100%">
                  <el-option label="JSON" value="json" />
                  <el-option label="HTML" value="html" />
                  <el-option label="Markdown" value="markdown" />
                </el-select>
              </el-form-item>
              <el-form-item label="输出目录">
                <el-input v-model="selectedNode.properties.node_data.reporter_config.output_dir" placeholder="/tmp/test_reports" />
              </el-form-item>
              <el-form-item label="输出字段">
                <el-input v-model="selectedNode.properties.node_data.reporter_config.output_field" placeholder="test_report" />
              </el-form-item>
            </template>

            <el-form-item>
              <el-button type="danger" size="small" @click="handleDeleteNode">删除节点</el-button>
            </el-form-item>
          </el-form>
        </template>
        <template v-else>
          <div class="no-selection">请选择节点进行配置</div>
        </template>
      </div>
    </div>

    <!-- 分支选择对话框 -->
    <el-dialog v-model="branchSelectVisible" title="选择分支" width="400px">
      <el-form label-width="80px">
        <el-form-item label="分支">
          <el-select v-model="selectedBranch" style="width: 100%">
            <el-option
              v-for="branch in (nodes.find(n => n.id === pendingEdge?.source)?.properties?.node_data?.branches || [])"
              :key="branch.name"
              :label="branch.name"
              :value="branch.name"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cancelBranchSelect">取消</el-button>
        <el-button type="primary" @click="confirmBranchSelect">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { workflowAPI } from '@/api/workflow'
import { knowledgeApi } from '@/api/knowledge'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const isEdit = ref(true)
const canvasRef = ref(null)
const zoom = ref(1)

const appId = computed(() => route.params.id ? Number(route.params.id) : null)
const isNewApp = computed(() => route.path === '/workflow/new')

const nodes = ref([])
const edges = ref([])
const selectedNode = ref(null)
const isConnecting = ref(false)
const connectSource = ref(null)
const connectStartPos = ref(null) // { x, y } 起始锚点位置
const mousePos = ref({ x: 0, y: 0 }) // 当前鼠标位置
const hoveredTargetNode = ref(null) // 鼠标悬停的目标节点
const knowledgeBases = ref([]) // 知识库列表

// 分支选择相关
const branchSelectVisible = ref(false)
const pendingEdge = ref(null)
const selectedBranch = ref('')

const nodeTypes = [
  { type: 'start', name: '开始', icon: '▶' },
  { type: 'reply', name: '直接回复', icon: '💬' },
  { type: 'llm-chat', name: 'AI 对话', icon: '🤖' },
  { type: 'knowledge-search', name: '知识库搜索', icon: '📚' },
  { type: 'condition', name: '条件分支', icon: '🔀' },
  { type: 'llm-decision', name: 'LLM 决策', icon: '🧠' },
  { type: 'data-fetch', name: '数据采集', icon: '📥' },
  { type: 'data-clean', name: '数据清洗', icon: '🧹' },
  { type: 'data-validate', name: '数据质检', icon: '✅' },
  { type: 'data-deliver', name: '数据分发', icon: '📤' },
  { type: 'test-generator', name: '测试生成', icon: '🧪' },
  { type: 'test-executor', name: '测试执行', icon: '⚙️' },
  { type: 'test-analyzer', name: '测试分析', icon: '🔍' },
  { type: 'test-reporter', name: '测试报告', icon: '📊' },
]

let nodeIdCounter = 1
let edgeIdCounter = 1
let draggingNode = null
let nodeDragOffset = { x: 0, y: 0 }

const getNodeIcon = (type) => {
  return nodeTypes.find(n => n.type === type)?.icon || '❓'
}

const getNodeName = (type) => {
  return nodeTypes.find(n => n.type === type)?.name || '未知'
}

const getNodePreview = (node) => {
  const data = node.properties?.node_data || {}
  switch (node.type) {
    case 'reply':
      return data.content?.substring(0, 30) || '点击配置回复内容'
    case 'llm-chat':
      return data.prompt?.substring(0, 30) || '点击配置提示词'
    case 'knowledge-search':
      return `返回 ${data.top_n || 3} 条`
    case 'condition':
      return data.condition_type === 'and' ? '并且' : '或者'
    default:
      return ''
  }
}

const getEdgePath = (edge) => {
  const sourceNode = nodes.value.find(n => n.id === edge.source)
  const targetNode = nodes.value.find(n => n.id === edge.target)
  if (!sourceNode || !targetNode) return ''

  const sourceX = sourceNode.x + 100
  const sourceY = sourceNode.y + 60
  const targetX = targetNode.x + 100
  const targetY = targetNode.y

  const midY = (sourceY + targetY) / 2

  return `M ${sourceX} ${sourceY} C ${sourceX} ${midY}, ${targetX} ${midY}, ${targetX} ${targetY}`
}

const onDragStart = (event, nodeType) => {
  draggingNode = nodeType
}

const onDrop = (event) => {
  if (!draggingNode) return

  const rect = canvasRef.value.getBoundingClientRect()
  const x = (event.clientX - rect.left) / zoom.value - 100
  const y = (event.clientY - rect.top) / zoom.value - 30

  const newNode = {
    id: `${draggingNode.type}-${nodeIdCounter++}`,
    type: draggingNode.type,
    x,
    y,
    properties: {
      node_data: {
        name: draggingNode.name,
        ...getDefaultNodeData(draggingNode.type)
      }
    }
  }

  nodes.value.push(newNode)
  draggingNode = null
}

const getDefaultNodeData = (type) => {
  switch (type) {
    case 'reply':
      return { content: '您好，有什么可以帮您的？' }
    case 'llm-chat':
      return {
        prompt: '已知信息：\n{data}\n\n问题：{question}\n\n请根据已知信息回答问题。',
        temperature: 0.7
      }
    case 'knowledge-search':
      return { kb_id: null, top_n: 3, similarity: 0.6 }
    case 'condition':
      return {
        condition_type: 'and',
        branches: [{ name: '分支1', conditions: [] }]
      }
    case 'llm-decision':
      return {
        decision_prompt: '根据用户意图和上下文，选择最合适的处理分支',
        default_branch: '',
        branches: []
      }
    case 'data-fetch':
      return {
        fetch_config: {
          source_type: 'context',
          source_config: { source_key: 'raw_data' },
          output_field: 'fetched_data'
        }
      }
    case 'data-clean':
      return {
        clean_config: {
          input_field: 'fetched_data',
          output_field: 'cleaned_data',
          operations: []
        }
      }
    case 'data-validate':
      return {
        validate_config: {
          input_field: 'cleaned_data',
          output_field: 'valid_data',
          strict_mode: false,
          rules: []
        }
      }
    case 'data-deliver':
      return {
        deliver_config: {
          input_field: 'valid_data',
          target_type: 'context',
          context_config: { target_key: 'final_result' }
        }
      }
    case 'test-generator':
      return {
        test_config: {
          target_type: 'workflow',
          target_content: { name: '', nodes: [], nodes_str: '' },
          output_field: 'test_cases',
          max_cases: 20
        }
      }
    case 'test-executor':
      return {
        executor_config: {
          test_cases_field: 'test_cases',
          output_field: 'test_results',
          exec_mode: 'mock',
          priority_filter: []
        }
      }
    case 'test-analyzer':
      return {
        analyzer_config: {
          test_results_field: 'test_results',
          output_field: 'analysis_result',
          use_llm_analysis: true
        }
      }
    case 'test-reporter':
      return {
        reporter_config: {
          test_results_field: 'test_results',
          analysis_field: 'analysis_result',
          output_field: 'test_report',
          format: 'json',
          output_dir: '/tmp/test_reports'
        }
      }
    default:
      return {}
  }
}

const onCanvasClick = () => {
  selectedNode.value = null
  if (isConnecting.value) {
    isConnecting.value = false
    connectSource.value = null
    connectStartPos.value = null
    document.removeEventListener('mousemove', onMouseMove)
  }
}

const onNodeClick = (node) => {
  if (isConnecting.value && connectSource.value) {
    // 建立连接
    if (connectSource.value.id !== node.id) {
      const sourceNode = nodes.value.find(n => n.id === connectSource.value.id)
      // 如果是从条件节点连线，需要选择分支
      if (sourceNode && sourceNode.type === 'condition') {
        const branches = sourceNode.properties?.node_data?.branches || []
        if (branches.length > 1) {
          // 多分支，弹出选择
          pendingEdge.value = {
            id: `e${edgeIdCounter++}`,
            source: connectSource.value.id,
            target: node.id
          }
          selectedBranch.value = branches[0].name
          branchSelectVisible.value = true
          return
        } else if (branches.length === 1) {
          // 单分支直接使用
          edges.value.push({
            id: `e${edgeIdCounter++}`,
            source: connectSource.value.id,
            target: node.id,
            branch: branches[0].name
          })
        } else {
          edges.value.push({
            id: `e${edgeIdCounter++}`,
            source: connectSource.value.id,
            target: node.id
          })
        }
      } else {
        edges.value.push({
          id: `e${edgeIdCounter++}`,
          source: connectSource.value.id,
          target: node.id
        })
      }
    }
    isConnecting.value = false
    connectSource.value = null
    connectStartPos.value = null
    document.removeEventListener('mousemove', onMouseMove)
  } else {
    selectedNode.value = node
  }
}

const confirmBranchSelect = () => {
  if (pendingEdge.value) {
    edges.value.push({
      ...pendingEdge.value,
      branch: selectedBranch.value
    })

    // 如果目标节点是知识库搜索节点，自动设置该分支对应的知识库
    const targetNode = nodes.value.find(n => n.id === pendingEdge.value.target)
    if (targetNode && targetNode.type === 'knowledge-search') {
      // 优先使用分支知识库映射
      const branchKbMapping = targetNode.properties?.node_data?.branch_kb_mapping || []
      const mapping = branchKbMapping.find(m => m.branch === selectedBranch.value)
      if (mapping && mapping.kb_id) {
        targetNode.properties.node_data.kb_id = mapping.kb_id
      } else {
        // 否则根据分支名称自动匹配知识库（名称相同则自动选中）
        const matchedKb = knowledgeBases.value.find(kb => kb.name === selectedBranch.value)
        if (matchedKb) {
          targetNode.properties.node_data.kb_id = matchedKb.id
        }
      }
    }
  }
  branchSelectVisible.value = false
  pendingEdge.value = null
  isConnecting.value = false
  connectSource.value = null
  connectStartPos.value = null
  document.removeEventListener('mousemove', onMouseMove)
}

const cancelBranchSelect = () => {
  branchSelectVisible.value = false
  pendingEdge.value = null
  isConnecting.value = false
  connectSource.value = null
  connectStartPos.value = null
  document.removeEventListener('mousemove', onMouseMove)
}

const onNodeMouseDown = (event, node) => {
  if (event.button !== 0) return

  const startX = event.clientX
  const startY = event.clientY
  const originalX = node.x
  const originalY = node.y

  const onMouseMove = (e) => {
    const dx = (e.clientX - startX) / zoom.value
    const dy = (e.clientY - startY) / zoom.value
    node.x = originalX + dx
    node.y = originalY + dy
  }

  const onMouseUp = () => {
    document.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseup', onMouseUp)
  }

  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

const onAnchorClick = (node, anchor) => {
  if (!isConnecting.value) {
    isConnecting.value = true
    connectSource.value = node
    // 计算起始锚点位置
    const sourceX = node.x + 100
    const sourceY = anchor === 'top' ? node.y : node.y + 60
    connectStartPos.value = { x: sourceX, y: sourceY }
    document.addEventListener('mousemove', onMouseMove)
  }
}

const onMouseMove = (e) => {
  if (!isConnecting.value || !canvasRef.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  mousePos.value = {
    x: (e.clientX - rect.left) / zoom.value,
    y: (e.clientY - rect.top) / zoom.value
  }
}

const getTempEdgePath = () => {
  if (!connectStartPos.value) return ''
  const sourceX = connectStartPos.value.x
  const sourceY = connectStartPos.value.y
  const targetX = mousePos.value.x
  const targetY = mousePos.value.y
  const midY = (sourceY + targetY) / 2
  return `M ${sourceX} ${sourceY} C ${sourceX} ${midY}, ${targetX} ${midY}, ${targetX} ${targetY}`
}

const onCanvasMouseMove = (e) => {
  if (!isConnecting.value || !canvasRef.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  mousePos.value = {
    x: (e.clientX - rect.left) / zoom.value,
    y: (e.clientY - rect.top) / zoom.value
  }
}

const onEdgeClick = (edge) => {
  // 可选中边进行删除
  const index = edges.value.findIndex(e => e.id === edge.id)
  if (index !== -1) {
    edges.value.splice(index, 1)
  }
}

const handleDeleteNode = () => {
  if (!selectedNode.value) return

  const index = nodes.value.findIndex(n => n.id === selectedNode.value.id)
  if (index !== -1) {
    nodes.value.splice(index, 1)
  }

  // 删除关联的边
  edges.value = edges.value.filter(
    e => e.source !== selectedNode.value.id && e.target !== selectedNode.value.id
  )

  selectedNode.value = null
}

const addBranch = () => {
  if (!selectedNode.value) return
  const branches = selectedNode.value.properties.node_data.branches || []
  branches.push({
    name: `分支${branches.length + 1}`,
    conditions: []
  })
  selectedNode.value.properties.node_data.branches = branches
}

const removeBranch = (index) => {
  if (!selectedNode.value) return
  selectedNode.value.properties.node_data.branches.splice(index, 1)
}

const addCondition = (branchIndex) => {
  if (!selectedNode.value) return
  const branches = selectedNode.value.properties.node_data.branches
  if (branches && branches[branchIndex]) {
    branches[branchIndex].conditions.push({
      field: 'question',
      operator: 'contains',
      value: ''
    })
  }
}

const removeCondition = (branchIndex, condIndex) => {
  if (!selectedNode.value) return
  const branches = selectedNode.value.properties.node_data.branches
  if (branches && branches[branchIndex]) {
    branches[branchIndex].conditions.splice(condIndex, 1)
  }
}

// 获取所有分支名称（用于分支知识库映射）
const getAllBranches = () => {
  const branches = []
  for (const node of nodes.value) {
    if (node.type === 'condition') {
      const nodeBranches = node.properties?.node_data?.branches || []
      for (const branch of nodeBranches) {
        if (branch.name && !branches.includes(branch.name)) {
          branches.push(branch.name)
        }
      }
    }
  }
  return branches
}

const addBranchKbMapping = () => {
  if (!selectedNode.value) return
  const mappings = selectedNode.value.properties.node_data.branch_kb_mapping || []
  mappings.push({ branch: '', kb_id: null })
  selectedNode.value.properties.node_data.branch_kb_mapping = mappings
}

const removeBranchKbMapping = (index) => {
  if (!selectedNode.value) return
  const mappings = selectedNode.value.properties.node_data.branch_kb_mapping || []
  if (mappings[index]) {
    mappings.splice(index, 1)
  }
}

// ==================== 数据处理节点相关 ====================

// 清洗操作
const addCleanOp = () => {
  if (!selectedNode.value) return
  const config = selectedNode.value.properties.node_data.clean_config
  if (!config.operations) config.operations = []
  config.operations.push({ type: 'dedup', config: {} })
}

const removeCleanOp = (index) => {
  if (!selectedNode.value) return
  const config = selectedNode.value.properties.node_data.clean_config
  if (config.operations && config.operations[index]) {
    config.operations.splice(index, 1)
  }
}

const onCleanOpTypeChange = (op) => {
  // 根据操作类型初始化默认配置
  if (op.type === 'dedup') {
    op.config = { key_fields: [], key_fields_str: '' }
  } else if (op.type === 'format_field') {
    op.config = { field: '', format_type: 'trim' }
  } else if (op.type === 'remove_field') {
    op.config = { fields: [], fields_str: '' }
  } else if (op.type === 'rename_field') {
    op.config = { mapping: {}, mapping_str: '' }
  } else if (op.type === 'filter_condition') {
    op.config = { field: '', operator: 'eq', value: '' }
  } else if (op.type === 'regex_replace') {
    op.config = { field: '', pattern: '', replacement: '' }
  } else if (op.type === 'filter_empty') {
    op.config = { fields: [], mode: 'any' }
  }
}

const parseRenameMapping = (config) => {
  const mapping = {}
  const pairs = config.mapping_str.split(',')
  for (const pair of pairs) {
    const [oldKey, newKey] = pair.split(':').map(s => s.trim())
    if (oldKey && newKey) {
      mapping[oldKey] = newKey
    }
  }
  config.mapping = mapping
}

// 校验规则
const addValidateRule = () => {
  if (!selectedNode.value) return
  const config = selectedNode.value.properties.node_data.validate_config
  if (!config.rules) config.rules = []
  config.rules.push({ type: 'required', config: { fields: [], fields_str: '' } })
}

const removeValidateRule = (index) => {
  if (!selectedNode.value) return
  const config = selectedNode.value.properties.node_data.validate_config
  if (config.rules && config.rules[index]) {
    config.rules.splice(index, 1)
  }
}

const onValidateRuleTypeChange = (rule) => {
  // 根据规则类型初始化默认配置
  if (rule.type === 'required') {
    rule.config = { fields: [], fields_str: '' }
  } else if (rule.type === 'type') {
    rule.config = { field: '', expected_type: 'string' }
  } else if (rule.type === 'range') {
    rule.config = { field: '', min: null, max: null }
  } else if (rule.type === 'pattern') {
    rule.config = { field: '', pattern: '', message: '格式不正确' }
  } else if (rule.type === 'unique') {
    rule.config = { fields: [], fields_str: '' }
  }
}

// 测试生成器节点
const parseNodesStr = () => {
  if (!selectedNode.value) return
  const nodesStr = selectedNode.value.properties.node_data.test_config.target_content.nodes_str || ''
  const types = nodesStr.split(',').map(s => s.trim()).filter(s => s)
  selectedNode.value.properties.node_data.test_config.target_content.nodes = types.map(t => ({ type: t }))
}

const handleSave = async () => {
  const workFlow = { nodes: nodes.value, edges: edges.value }

  try {
    if (isNewApp.value) {
      await workflowAPI.create({
        name: '新工作流',
        type: 'WORK_FLOW',
        work_flow: workFlow
      })
      ElMessage.success('创建成功')
    } else if (appId.value) {
      await workflowAPI.update(appId.value, { work_flow: workFlow })
      ElMessage.success('保存成功')
    }
    router.push('/workflow')
  } catch (error) {
    console.error('保存失败', error)
  }
}

const goBack = () => {
  router.push('/workflow')
}

const loadData = async () => {
  if (!appId.value) {
    // 新建模式，初始化默认工作流
    nodes.value = [
      {
        id: 'start',
        type: 'start',
        x: 100,
        y: 200,
        properties: { node_data: { name: '开始' } }
      }
    ]
    return
  }

  loading.value = true
  try {
    const res = await workflowAPI.get(appId.value)
    // res 是 ApplicationResponse 对象
    const workFlow = res.work_flow || { nodes: [], edges: [] }
    nodes.value = workFlow.nodes || []
    edges.value = workFlow.edges || []
  } catch (error) {
    console.error('加载数据失败', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
  loadKnowledgeBases()
})

const loadKnowledgeBases = async () => {
  try {
    const res = await knowledgeApi.list()
    knowledgeBases.value = res || []
  } catch (error) {
    console.error('加载知识库失败', error)
  }
}
</script>

<style scoped lang="scss">
.workflow-editor {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f5f5;

  .header {
    display: flex;
    align-items: center;
    gap: 20px;
    padding: 16px 20px;
    background: #fff;
    border-bottom: 1px solid #e8e8e8;

    h2 {
      margin: 0;
      flex: 1;
    }
  }

  .editor-container {
    flex: 1;
    display: flex;
    overflow: hidden;
  }

  .node-panel {
    width: 200px;
    background: #fff;
    border-right: 1px solid #e8e8e8;
    padding: 16px;

    h4 {
      margin: 0 0 16px 0;
    }

    .node-list {
      .node-item {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 10px 12px;
        margin-bottom: 8px;
        background: #f5f5f5;
        border-radius: 6px;
        cursor: grab;
        transition: all 0.2s;

        &:hover {
          background: #e8e8e8;
        }

        .node-icon {
          font-size: 16px;
        }
      }
    }
  }

  .canvas {
    flex: 1;
    overflow: auto;
    position: relative;

    .canvas-content {
      position: relative;
      width: 2000px;
      height: 1500px;
      background: #fff;
      background-image: radial-gradient(circle, #ddd 1px, transparent 1px);
      background-size: 20px 20px;
    }

    .edges-svg {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;

      .edge-path {
        pointer-events: stroke;
        cursor: pointer;

        &:hover {
          stroke: #1890ff;
          stroke-width: 3;
        }
      }
    }
  }

  .flow-node {
    position: absolute;
    width: 200px;
    background: #fff;
    border: 2px solid #e8e8e8;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    cursor: move;
    transition: border-color 0.2s;

    &.selected {
      border-color: #1890ff;
      box-shadow: 0 0 0 3px rgba(24, 144, 255, 0.2);
    }

    &.node-start {
      border-color: #52c41a;
      background: #f6ffed;
    }

    &.node-reply {
      border-color: #1890ff;
      background: #e6f7ff;
    }

    &.node-llm-chat {
      border-color: #722ed1;
      background: #f9f0ff;
    }

    &.node-knowledge-search {
      border-color: #fa8c16;
      background: #fff7e6;
    }

    &.node-condition {
      border-color: #eb2f96;
      background: #fff0f3;
    }

    .node-header {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 12px;
      border-bottom: 1px solid #e8e8e8;
      background: rgba(0, 0, 0, 0.02);

      .node-icon {
        font-size: 14px;
      }

      .node-title {
        font-size: 13px;
        font-weight: 500;
      }
    }

    .node-body {
      padding: 10px 12px;

      .node-preview {
        font-size: 12px;
        color: #666;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
    }

    .node-anchor {
      position: absolute;
      width: 12px;
      height: 12px;
      background: #fff;
      border: 2px solid #1890ff;
      border-radius: 50%;
      cursor: crosshair;

      &.top {
        top: -6px;
        left: 50%;
        transform: translateX(-50%);
      }

      &.bottom {
        bottom: -6px;
        left: 50%;
        transform: translateX(-50%);
      }
    }
  }

  .property-panel {
    width: 320px;
    background: #fff;
    border-left: 1px solid #e8e8e8;
    padding: 16px;
    overflow-y: auto;

    h4 {
      margin: 0 0 16px 0;
    }

    .no-selection {
      color: #999;
      text-align: center;
      padding: 40px 0;
    }

    .branches-config {
      width: 100%;

      .branch-item {
        background: #f5f5f5;
        border-radius: 6px;
        padding: 12px;
        margin-bottom: 12px;

        .branch-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
          font-weight: 500;
        }

        .condition-list {
          .condition-label {
            font-size: 14px;
            color: #606266;
            margin-bottom: 8px;
          }
          .condition-row {
            display: flex;
            gap: 8px;
            margin-bottom: 8px;
            align-items: center;
            flex-wrap: wrap;
          }
        }
      }
    }
  }

  .branch-kb-mapping {
    width: 100%;

    .mapping-row {
      display: flex;
      gap: 8px;
      margin-bottom: 8px;
      align-items: center;
    }
  }
}
</style>
