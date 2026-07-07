<template>
  <div class="workflow-list">
    <div class="header">
      <h2>工作流应用</h2>
      <el-button type="primary" @click="handleCreate">创建应用</el-button>
    </div>

    <el-card class="search-card">
      <el-form :inline="true">
        <el-form-item label="关键词">
          <el-input v-model="searchKeyword" placeholder="搜索应用名称" clearable />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-table :data="tableData" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" label="应用名称" min-width="150" />
      <el-table-column prop="desc" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="type" label="类型" width="120">
        <template #default="{ row }">
          <el-tag :type="row.type === 'WORK_FLOW' ? 'success' : 'info'">
            {{ row.type === 'WORK_FLOW' ? '工作流' : '简易' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'warning'">
            {{ row.status === 1 ? '已发布' : '未发布' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" min-width="300" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
          <el-button size="small" @click="handleChat(row)">对话</el-button>
          <el-button
            v-if="row.status === 0"
            type="success"
            size="small"
            @click="handlePublish(row)"
          >
            发布
          </el-button>
          <el-button type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      :current-page="currentPage"
      :page-size="pageSize"
      :total="total"
      :page-sizes="[10, 20, 50]"
      layout="total, sizes, prev, pager, next"
      @size-change="handleSizeChange"
      @current-change="handleCurrentChange"
      class="pagination"
    />

    <!-- 创建/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      @closed="handleDialogClosed"
    >
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="100px">
        <el-form-item label="应用名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入应用名称" />
        </el-form-item>
        <el-form-item label="描述" prop="desc">
          <el-input v-model="formData.desc" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="formData.type" placeholder="请选择类型">
            <el-option label="简易模式" value="SIMPLE" />
            <el-option label="工作流模式" value="WORK_FLOW" />
          </el-select>
        </el-form-item>
        <el-form-item label="开场白" prop="prologue">
          <el-input
            v-model="formData.prologue"
            type="textarea"
            :rows="3"
            placeholder="请输入开场白"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- 聊天对话框 -->
    <el-dialog v-model="chatDialogVisible" title="工作流对话" width="700px">
      <div class="chat-container">
        <div class="chat-messages" ref="chatMessagesRef">
          <div
            v-for="(msg, index) in chatMessages"
            :key="index"
            :class="['message', msg.role]"
          >
            <div class="message-content">{{ msg.content }}</div>
          </div>
        </div>
        <div class="chat-stats" v-if="currentUsage">
          <span>Prompt Tokens: {{ currentUsage.prompt_tokens }}</span>
          <span>Completion Tokens: {{ currentUsage.completion_tokens }}</span>
          <span>Total Tokens: {{ currentUsage.total_tokens }}</span>
          <span>耗时: {{ currentRunTime }}ms</span>
        </div>
        <div class="chat-input">
          <el-input
            v-model="chatMessage"
            placeholder="请输入问题..."
            :disabled="chatLoading"
            @keyup.enter="handleSendMessage"
          >
            <template #append>
              <el-button @click="handleSendMessage" :disabled="!chatMessage.trim() || chatLoading">
                {{ chatLoading ? '思考中...' : '发送' }}
              </el-button>
            </template>
          </el-input>
          <el-switch
            v-model="useStream"
            active-text="流式"
            inactive-text="普通"
            style="margin-left: 8px"
          />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { workflowAPI } from '@/api/workflow'

const router = useRouter()

const loading = ref(false)
const tableData = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')

const dialogVisible = ref(false)
const dialogTitle = ref('创建应用')
const submitLoading = ref(false)
const formRef = ref(null)
const formData = reactive({
  name: '',
  desc: '',
  type: 'SIMPLE',
  prologue: ''
})
const formRules = {
  name: [{ required: true, message: '请输入应用名称', trigger: 'blur' }]
}

const chatDialogVisible = ref(false)
const chatMessages = ref([])
const chatMessage = ref('')
const chatLoading = ref(false)
const useStream = ref(true)
const currentAppId = ref(null)
const chatMessagesRef = ref(null)
const currentUsage = ref(null)
const currentRunTime = ref(0)

const loadData = async () => {
  loading.value = true
  try {
    const res = await workflowAPI.list({
      page: currentPage.value,
      page_size: pageSize.value,
      keyword: searchKeyword.value
    })
    tableData.value = res.data || []
    total.value = res.total || 0
  } catch (error) {
    console.error('加载数据失败', error)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadData()
}

const handleReset = () => {
  searchKeyword.value = ''
  handleSearch()
}

const handleCreate = () => {
  dialogTitle.value = '创建应用'
  Object.assign(formData, { name: '', desc: '', type: 'SIMPLE', prologue: '' })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  router.push(`/workflow/${row.id}`)
}

const handleDialogClosed = () => {
  formRef.value?.resetFields()
  currentAppId.value = null
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitLoading.value = true
  try {
    if (currentAppId.value) {
      await workflowAPI.update(currentAppId.value, formData)
      ElMessage.success('更新成功')
    } else {
      await workflowAPI.create(formData)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } catch (error) {
    console.error('操作失败', error)
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该应用吗？', '提示', {
      type: 'warning'
    })
    await workflowAPI.delete(row.id)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败', error)
    }
  }
}

const handlePublish = async (row) => {
  try {
    await workflowAPI.update(row.id, { status: 1 })
    ElMessage.success('发布成功')
    loadData()
  } catch (error) {
    console.error('发布失败', error)
  }
}

const handleChat = (row) => {
  currentAppId.value = row.id
  chatMessages.value = []
  currentUsage.value = null
  currentRunTime.value = 0
  chatDialogVisible.value = true
}

const handleSendMessage = async () => {
  if (!chatMessage.value.trim()) return

  const msg = chatMessage.value.trim()
  chatMessages.value.push({ role: 'user', content: msg })
  chatMessage.value = ''
  chatLoading.value = true

  // 滚动到底部
  setTimeout(() => {
    chatMessagesRef.value?.scrollTo({ top: chatMessagesRef.value.scrollHeight })
  }, 0)

  if (useStream.value) {
    // 流式
    chatMessages.value.push({ role: 'assistant', content: '正在思考中...' })
    const msgIndex = chatMessages.value.length - 1

    try {
      await workflowAPI.chatStream(
        currentAppId.value,
        msg,
        (chunk) => {
          // 首个内容块时移除"正在思考中"
          if (chatMessages.value[msgIndex].content === '正在思考中...' && chunk) {
            chatMessages.value[msgIndex].content = chunk
          } else {
            chatMessages.value[msgIndex].content += chunk
          }
          setTimeout(() => {
            chatMessagesRef.value?.scrollTo({ top: chatMessagesRef.value.scrollHeight })
          }, 0)
        },
        () => {
          chatLoading.value = false
        },
        (usage, run_time) => {
          currentUsage.value = usage
          currentRunTime.value = run_time
        }
      )
    } catch (error) {
      console.error('发送消息失败', error)
      chatMessages.value[msgIndex].content = '抱歉，发生了错误。'
      chatLoading.value = false
    }
  } else {
    // 普通模式
    try {
      const res = await workflowAPI.chat({
        application_id: currentAppId.value,
        message: msg
      })
      const answer = res?.answer || res?.data?.answer || ''
      if (answer) {
        chatMessages.value.push({ role: 'assistant', content: answer })
      } else {
        chatMessages.value.push({ role: 'assistant', content: '抱歉，未获取到有效回复。' })
      }
    } catch (error) {
      console.error('发送消息失败', error)
      chatMessages.value.push({ role: 'assistant', content: '抱歉，发生了错误。' })
    } finally {
      chatLoading.value = false
    }

    setTimeout(() => {
      chatMessagesRef.value?.scrollTo({ top: chatMessagesRef.value.scrollHeight })
    }, 0)
  }
}

const handleSizeChange = () => {
  loadData()
}

const handleCurrentChange = () => {
  loadData()
}

onMounted(() => {
  loadData()
})
</script>

<style scoped lang="scss">
.workflow-list {
  padding: 20px;

  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;

    h2 {
      margin: 0;
    }
  }

  .search-card {
    margin-bottom: 20px;
  }

  .pagination {
    margin-top: 20px;
    display: flex;
    justify-content: flex-end;
  }
}

.chat-container {
  display: flex;
  flex-direction: column;
  height: 500px;

  .chat-messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    background: #f5f5f5;
    border-radius: 8px;
    margin-bottom: 20px;

    .message {
      margin-bottom: 16px;
      display: flex;

      &.user {
        justify-content: flex-end;

        .message-content {
          background: #1890ff;
          color: #fff;
          border-radius: 16px 16px 4px 16px;
        }
      }

      &.assistant {
        justify-content: flex-start;

        .message-content {
          background: #fff;
          border-radius: 16px 16px 16px 4px;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }
      }

      .message-content {
        max-width: 70%;
        padding: 12px 16px;
        word-break: break-all;
      }
    }
  }

  .chat-stats {
    display: flex;
    gap: 16px;
    padding: 8px 12px;
    background: #f0f0f0;
    border-radius: 4px;
    margin-bottom: 12px;
    font-size: 12px;
    color: #666;

    span {
      white-space: nowrap;
    }
  }

  .chat-input {
    display: flex;

    .el-input {
      flex: 1;
    }
  }
}
</style>
