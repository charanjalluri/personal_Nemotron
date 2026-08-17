import React, { useState, useRef } from 'react'
import { useAppStore } from '../store/useAppStore'
import { conversationsApi } from '../services/api'

const MODE_CONFIG = {
  chat:     { label: 'Chat',  icon: 'chat'     },
  document: { label: 'Docs',  icon: 'docs'     },
  code:     { label: 'Code',  icon: 'code'     },
  agent:    { label: 'Agent', icon: 'agent'    },
}

function ModeIcon({ type }) {
  const icons = {
    chat:  <path d="M2 3h20v14H2zM7 17l-3 4h16l-3-4" strokeWidth="1.5" strokeLinejoin="round"/>,
    docs:  <><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeWidth="1.5"/><polyline points="14,2 14,8 20,8" strokeWidth="1.5"/></>,
    code:  <><polyline points="16,18 22,12 16,6" strokeWidth="1.5"/><polyline points="8,6 2,12 8,18" strokeWidth="1.5"/></>,
    agent: <><circle cx="12" cy="8" r="4" strokeWidth="1.5"/><path d="M8 16s0-4 4-4 4 4 4 4" strokeWidth="1.5"/><path d="M4 20h16" strokeWidth="1.5"/></>,
  }
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" aria-hidden="true">
      {icons[type]}
    </svg>
  )
}

export default function Sidebar() {
  const {
    conversations, activeConversationId, mode,
    setMode, setActiveConversation, addConversation,
    updateConversation, removeConversation, searchQuery,
    setSearchQuery, setSettingsOpen, clearMessages, setMessages
  } = useAppStore()

  const [renamingId, setRenamingId] = useState(null)
  const [renameValue, setRenameValue] = useState('')
  const renameRef = useRef(null)

  const filtered = conversations.filter((c) =>
    c.title.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const handleNewChat = async () => {
    try {
      const res = await conversationsApi.create(mode)
      const conv = res.data
      addConversation(conv)
      setActiveConversation(conv.id)
      clearMessages()
    } catch (e) {
      console.error('Failed to create conversation', e)
    }
  }

  const handleSelect = async (conv) => {
    if (conv.id === activeConversationId) return
    try {
      const res = await conversationsApi.get(conv.id)
      setActiveConversation(conv.id)
      setMessages(res.data.messages || [])
    } catch {
      setActiveConversation(conv.id)
      setMessages([])
    }
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    if (!window.confirm('Delete this conversation?')) return
    try {
      await conversationsApi.delete(id)
      removeConversation(id)
      if (activeConversationId === id) clearMessages()
    } catch {}
  }

  const handleRenameStart = (e, conv) => {
    e.stopPropagation()
    setRenamingId(conv.id)
    setRenameValue(conv.title)
    setTimeout(() => renameRef.current?.focus(), 50)
  }

  const handleRenameSubmit = async (id) => {
    if (!renameValue.trim()) { setRenamingId(null); return }
    try {
      await conversationsApi.rename(id, renameValue.trim())
      updateConversation(id, { title: renameValue.trim() })
    } catch {}
    setRenamingId(null)
  }

  // Group conversations
  const groups = { today: [], yesterday: [], older: [] }
  const now = new Date()
  filtered.forEach((c) => {
    const diff = (now - new Date(c.updated_at)) / (1000 * 60 * 60 * 24)
    if (diff < 1) groups.today.push(c)
    else if (diff < 2) groups.yesterday.push(c)
    else groups.older.push(c)
  })

  const renderGroup = (label, convs) => {
    if (!convs.length) return null
    return (
      <div key={label}>
        <div className="sidebar-group-label">{label}</div>
        {convs.map((c) => (
          <div
            key={c.id}
            className={`conv-item ${c.id === activeConversationId ? 'active' : ''}`}
            onClick={() => handleSelect(c)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === 'Enter' && handleSelect(c)}
          >
            <span className="conv-icon" aria-hidden="true">
              <ModeIcon type={c.mode || 'chat'} />
            </span>

            {renamingId === c.id ? (
              <input
                ref={renameRef}
                value={renameValue}
                onChange={(e) => setRenameValue(e.target.value)}
                onBlur={() => handleRenameSubmit(c.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleRenameSubmit(c.id)
                  if (e.key === 'Escape') setRenamingId(null)
                }}
                onClick={(e) => e.stopPropagation()}
                style={{
                  flex: 1,
                  background: 'var(--c-surface-3)',
                  border: '1px solid var(--c-accent)',
                  borderRadius: 'var(--r-xs)',
                  color: 'var(--c-text)',
                  padding: '1px 5px',
                  fontSize: 12,
                  outline: 'none',
                  fontFamily: 'inherit',
                }}
              />
            ) : (
              <span className="conv-title" title={c.title}>{c.title}</span>
            )}

            <div className="conv-actions">
              <button
                className="conv-action-btn"
                onClick={(e) => handleRenameStart(e, c)}
                title="Rename"
                aria-label="Rename conversation"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
                  <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
                </svg>
              </button>
              <button
                className="conv-action-btn danger"
                onClick={(e) => handleDelete(e, c.id)}
                title="Delete"
                aria-label="Delete conversation"
              >
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polyline points="3,6 5,6 21,6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/>
                </svg>
              </button>
            </div>
          </div>
        ))}
      </div>
    )
  }

  return (
    <nav className="sidebar" aria-label="Application navigation">
      {/* Wordmark + New Chat */}
      <div className="sidebar-header">
        <div className="sidebar-wordmark">
          <span className="sidebar-wordmark-name">Nemotron Studio</span>
          <span className="sidebar-wordmark-model">120B</span>
        </div>
        <button
          className="btn-new-chat"
          onClick={handleNewChat}
          title="New conversation (Alt+N)"
          aria-label="New conversation"
        >
          <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden="true">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          New
        </button>
      </div>

      {/* Search */}
      <div className="sidebar-search">
        <div className="search-wrapper">
          <span className="search-icon" aria-hidden="true">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
            </svg>
          </span>
          <input
            type="search"
            placeholder="Search conversations"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Search conversations"
          />
        </div>
      </div>

      {/* Conversations */}
      <div className="sidebar-conversations" role="list">
        {filtered.length === 0 ? (
          <div className="conv-empty">
            {searchQuery ? 'No results' : 'No conversations yet.\nStart a new chat to begin.'}
          </div>
        ) : (
          <>
            {renderGroup('Today', groups.today)}
            {renderGroup('Yesterday', groups.yesterday)}
            {renderGroup('Older', groups.older)}
          </>
        )}
      </div>

      {/* Footer: Modes + Settings */}
      <div className="sidebar-footer">
        <div className="mode-grid" role="group" aria-label="Mode selection">
          {Object.entries(MODE_CONFIG).map(([key, cfg]) => (
            <button
              key={key}
              className={`mode-btn ${mode === key ? 'active' : ''}`}
              onClick={() => setMode(key)}
              aria-pressed={mode === key}
              aria-label={`${cfg.label} mode`}
            >
              <span className="mode-icon" aria-hidden="true">
                <ModeIcon type={cfg.icon} />
              </span>
              {cfg.label}
            </button>
          ))}
        </div>
        <button
          className="btn-settings"
          onClick={() => setSettingsOpen(true)}
          aria-label="Open settings"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
            <circle cx="12" cy="12" r="3"/>
            <path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06A1.65 1.65 0 004.68 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06A1.65 1.65 0 009 4.68a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06A1.65 1.65 0 0019.4 9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/>
          </svg>
          Settings
        </button>
      </div>
    </nav>
  )
}
