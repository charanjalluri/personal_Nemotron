import React, { useEffect, useCallback, useRef } from 'react'
import Sidebar from './components/Sidebar'
import ChatArea from './components/ChatArea'
import InputBox from './components/InputBox'
import DocumentPanel from './components/DocumentPanel'
import ProjectPanel from './components/ProjectPanel'
import AgentPanel from './components/AgentPanel'
import GitPanel from './components/GitPanel'
import SettingsModal from './components/SettingsModal'
import { useAppStore } from './store/useAppStore'
import { conversationsApi, documentsApi, projectsApi, agentApi } from './services/api'
import { streamChat } from './services/streaming'
import './index.css'

export default function App() {
  const {
    mode, conversations, setConversations,
    activeConversationId, setActiveConversation,
    messages, addMessage, clearMessages, setMessages,
    isStreaming, setStreaming, streamingContent,
    appendStreamingContent, setStreamingContent, setStreamingCitations,
    resetStreaming, documents, setDocuments,
    selectedDocumentIds, activeProjectId, projects, setProjects,
    settingsOpen, setError, error,
    updateConversation, addConversation,
    selectedFilePath,
  } = useAppStore()

  const streamControllerRef = useRef(null)

  // Load initial data
  useEffect(() => {
    conversationsApi.list().then((r) => setConversations(r.data)).catch(() => {})
    documentsApi.list().then((r) => setDocuments(r.data)).catch(() => {})
    projectsApi.list().then((r) => setProjects(r.data)).catch(() => {})
  }, [])

  const ensureConversation = useCallback(async () => {
    if (activeConversationId) return activeConversationId
    const res = await conversationsApi.create(mode)
    const conv = res.data
    addConversation(conv)
    setActiveConversation(conv.id)
    return conv.id
  }, [activeConversationId, mode, addConversation, setActiveConversation])

  const handleSend = useCallback(async (text, file) => {
    // Handle file uploads
    if (text === '__file__' && file) {
      const ext = file.name.split('.').pop().toLowerCase()
      const codeExts = ['zip', 'py', 'js', 'ts', 'jsx', 'tsx', 'java', 'cpp', 'c', 'cs', 'go', 'rs']
      const docExts = ['pdf', 'txt', 'md', 'docx', 'csv', 'json']

      if (codeExts.includes(ext)) {
        // Upload as project
        const res = await projectsApi.upload(file)
        const newProj = { id: res.data.upload_id, name: res.data.name, status: 'processing', file_count: 0, total_size: 0 }
        useAppStore.getState().setProjects([newProj])
        useAppStore.getState().setActiveProject(res.data.upload_id)
        useAppStore.getState().setMode('code')
      } else if (docExts.includes(ext)) {
        // Upload as document
        const res = await documentsApi.upload(file)
        useAppStore.getState().addDocument(res.data)
        useAppStore.getState().setMode('document')
      }
      return
    }

    if (!text?.trim() || isStreaming) return

    try {
      const convId = await ensureConversation()

      // Add user message to UI
      const userMsg = { role: 'user', content: text, id: `user-${Date.now()}` }
      addMessage(userMsg)

      // Cancel any existing stream
      if (streamControllerRef.current) {
        streamControllerRef.current.abort()
      }

      // Handle agent mode differently
      if (mode === 'agent') {
        setStreaming(true)
        try {
          const res = await agentApi.run({
            message: text,
            conversation_id: convId,
            project_id: activeProjectId || null,
          })
          const result = res.data
          useAppStore.getState().setProposals(result.proposals || [])
          const aiMsg = {
            role: 'assistant',
            content: result.content || '',
            id: `ai-${Date.now()}`,
            toolCalls: result.tool_calls,
          }
          addMessage(aiMsg)
          // Update conversation title
          updateConversation(convId, { updated_at: new Date().toISOString() })
        } finally {
          setStreaming(false)
        }
        return
      }

      // Code analysis
      if (mode === 'code' && activeProjectId) {
        setStreaming(true)
        try {
          const res = await projectsApi.analyze(activeProjectId, text, convId, selectedFilePath)
          const { response, files_used } = res.data
          const aiMsg = {
            role: 'assistant',
            content: response,
            id: `ai-${Date.now()}`,
            filesUsed: files_used,
          }
          addMessage(aiMsg)
          updateConversation(convId, { updated_at: new Date().toISOString() })
        } finally {
          setStreaming(false)
        }
        return
      }

      // Streaming for chat and document modes
      setStreaming(true)
      setStreamingContent('')
      setStreamingCitations([])

      const controller = streamChat({
        message: text,
        conversationId: convId,
        mode,
        documentIds: mode === 'document' && selectedDocumentIds.length > 0 ? selectedDocumentIds : null,
        onStart: (newConvId) => {
          if (newConvId && newConvId !== convId) {
            setActiveConversation(newConvId)
          }
        },
        onToken: (chunk) => {
          appendStreamingContent(chunk)
        },
        onCitations: (citations) => {
          setStreamingCitations(citations)
        },
        onDone: (finalConvId) => {
          const finalContent = useAppStore.getState().streamingContent
          const finalCitations = useAppStore.getState().streamingCitations
          const aiMsg = {
            role: 'assistant',
            content: finalContent,
            id: `ai-${Date.now()}`,
            citations: finalCitations,
          }
          addMessage(aiMsg)
          resetStreaming()
          updateConversation(finalConvId || convId, { updated_at: new Date().toISOString() })
          // Refresh conversation list
          conversationsApi.list().then((r) => setConversations(r.data)).catch(() => {})
        },
        onError: (msg) => {
          const errMsg = {
            role: 'assistant',
            content: `❌ **Error**: ${msg}`,
            id: `err-${Date.now()}`,
          }
          addMessage(errMsg)
          resetStreaming()
        },
      })

      streamControllerRef.current = controller

    } catch (e) {
      setError(e.response?.data?.detail || e.message || 'Something went wrong')
      setStreaming(false)
    }
  }, [isStreaming, mode, activeConversationId, selectedDocumentIds, activeProjectId, ensureConversation])

  // Right panel based on mode
  const rightPanel = () => {
    if (mode === 'document') return <DocumentPanel />
    if (mode === 'code') return <ProjectPanel />
    if (mode === 'agent') return <AgentPanel />
    return null
  }

  const panel = rightPanel()

  return (
    <div className="app-layout">
      <Sidebar />

      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Main chat area */}
        <main className="main-content" aria-label="Main Workspace">
          {/* Header */}
          <header className="chat-header">
            <div className="chat-header-left">
              <div className="model-badge">
                <div className="model-badge-dot" />
                <span>Nemotron-3-Super-120B</span>
              </div>
              {mode !== 'chat' && (
                <span className="mode-badge">
                  {mode === 'document' ? 'RAG' :
                   mode === 'code' ? 'CODE' :
                   mode === 'agent' ? 'AGENT' :
                   mode === 'git' ? 'GIT' : ''}
                </span>
              )}
            </div>
            <div className="header-actions">
              {activeConversationId && (
                <button
                  className="btn-icon"
                  title="Clear conversation"
                  onClick={async () => {
                    if (!window.confirm('Clear this conversation?')) return
                    await conversationsApi.clear(activeConversationId)
                    clearMessages()
                  }}
                  aria-label="Clear conversation history"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                  </svg>
                </button>
              )}
              <button
                className="btn-icon"
                title="Git Integration"
                onClick={() => useAppStore.setState({ mode: 'git' })}
                aria-label="Open Git view"
                style={{ color: mode === 'git' ? 'var(--c-accent)' : undefined }}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/>
                  <path d="M18 15V9a4 4 0 0 0-4-4H9"/><line x1="6" y1="9" x2="6" y2="15"/>
                </svg>
              </button>
              <button
                className="btn-icon"
                title="Settings"
                onClick={() => useAppStore.setState({ settingsOpen: true })}
                aria-label="Open settings panel"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="12" cy="12" r="3"/>
                  <path d="M19.4 15a1.65 1.65 0 0 0.33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
                </svg>
              </button>
            </div>
          </header>

          {/* Error Banner */}
          {error && (
            <div className="error-banner">
              <span>{error}</span>
              <button onClick={() => useAppStore.setState({ error: null })} aria-label="Close error message">✕</button>
            </div>
          )}

          {/* Chat or Git view */}
          {mode === 'git' ? (
            <div style={{ flex: 1, overflow: 'auto' }}><GitPanel /></div>
          ) : (
            <ChatArea onSuggestion={handleSend} />
          )}

          {/* Input */}
          {mode !== 'git' && (
            <InputBox
              onSend={handleSend}
              disabled={isStreaming}
            />
          )}
        </main>

        {/* Side Panel for document/code/agent modes */}
        {panel}
      </div>

      {/* Settings Modal */}
      {settingsOpen && <SettingsModal />}
    </div>
  )
}
