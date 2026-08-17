import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
  headers: { 'Content-Type': 'application/json' },
})

// Conversations
export const conversationsApi = {
  list: () => api.get('/conversations'),
  create: (mode = 'chat') => api.post(`/conversations?mode=${mode}`),
  get: (id) => api.get(`/conversations/${id}`),
  rename: (id, title) => api.patch(`/conversations/${id}/rename`, { title }),
  delete: (id) => api.delete(`/conversations/${id}`),
  clear: (id) => api.delete(`/conversations/${id}/messages`),
  export: (id, format) => api.get(`/conversations/${id}/export/${format}`, { responseType: 'blob' }),
}

// Chat
export const chatApi = {
  send: (data) => api.post('/chat/send', data),
  // Stream handled separately via SSE
}

// Documents
export const documentsApi = {
  upload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/documents/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  list: () => api.get('/documents'),
  get: (id) => api.get(`/documents/${id}`),
  delete: (id) => api.delete(`/documents/${id}`),
  attach: (docId, convId) => api.post(`/documents/${docId}/attach/${convId}`),
}

// Projects
export const projectsApi = {
  upload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/projects/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 300000,
    })
  },
  list: () => api.get('/projects'),
  get: (id) => api.get(`/projects/${id}`),
  listFiles: (id) => api.get(`/projects/${id}/files`),
  getFile: (id, path) => api.get(`/projects/${id}/file?path=${encodeURIComponent(path)}`),
  analyze: (id, query, conversationId, activeFilePath = null) =>
    api.post(`/projects/${id}/analyze`, { query, conversation_id: conversationId, active_file_path: activeFilePath }),
  delete: (id) => api.delete(`/projects/${id}`),
}

// Agent
export const agentApi = {
  run: (data) => api.post('/agent/run', data),
  apply: (projectId, filePath, newContent, conversationId) =>
    api.post(`/agent/apply?project_id=${projectId}&file_path=${encodeURIComponent(filePath)}&conversation_id=${conversationId}`, newContent, {
      headers: { 'Content-Type': 'text/plain' },
    }),
}

// Settings
export const settingsApi = {
  get: () => api.get('/settings'),
  update: (data) => api.put('/settings', data),
  apiStatus: () => api.get('/settings/api-status'),
  clearData: () => api.post('/settings/clear-data'),
}

// Git
export const gitApi = {
  status: (repoPath = '.') => api.get(`/git/status?repo_path=${encodeURIComponent(repoPath)}`),
  diff: (repoPath = '.', filePath) =>
    api.get(`/git/diff?repo_path=${encodeURIComponent(repoPath)}${filePath ? `&file_path=${encodeURIComponent(filePath)}` : ''}`),
  log: (repoPath = '.', n = 20) => api.get(`/git/log?repo_path=${encodeURIComponent(repoPath)}&n=${n}`),
}

export default api
