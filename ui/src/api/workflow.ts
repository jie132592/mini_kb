import request from './request'

export const workflowAPI = {
  // 获取应用列表
  list: (params?: { page?: number; page_size?: number; keyword?: string }) => {
    return request.get('/workflow/applications', { params })
  },

  // 创建应用
  create: (data: {
    name: string
    desc?: string
    type?: string
    prologue?: string
    model_id?: number
    knowledge_setting?: Record<string, any>
    model_setting?: Record<string, any>
    model_params_setting?: Record<string, any>
  }) => {
    return request.post('/workflow/applications', data)
  },

  // 获取应用详情
  get: (id: number) => {
    return request.get(`/workflow/applications/${id}`)
  },

  // 更新应用
  update: (id: number, data: any) => {
    return request.put(`/workflow/applications/${id}`, data)
  },

  // 删除应用
  delete: (id: number) => {
    return request.delete(`/workflow/applications/${id}`)
  },

  // 对话
  chat: (data: { application_id: number; message: string }) => {
    return request.post('/workflow/chat', data)
  },

  // 流式对话
  chatStream: (
    appId: number,
    message: string,
    onMessage: (content: string) => void,
    onDone: () => void,
    onUsage?: (usage: { prompt_tokens: number; completion_tokens: number; total_tokens: number }, run_time: number) => void
  ) => {
    const token = localStorage.getItem('token')
    return fetch(`/api/workflow/chat/${appId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ message })
    }).then(async response => {
      if (!response.ok) throw new Error('请求失败')
      const reader = response.body?.getReader()
      if (!reader) throw new Error('无法读取流')

      const decoder = new TextDecoder()
      const read = () => {
        reader.read().then(({ done, value }) => {
          if (done) {
            onDone()
            return
          }
          const chunk = decoder.decode(value)
          const lines = chunk.split('\n')
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6))
                if (data.content) onMessage(data.content)
                if (data.done && data.usage && onUsage) {
                  onUsage(data.usage, data.run_time || 0)
                }
              } catch {}
            }
          }
          read()
        })
      }
      read()
    }).catch(err => {
      onDone()
      throw err
    })
  }
}
