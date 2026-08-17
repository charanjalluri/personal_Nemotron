import React, { useRef, useState, useCallback } from 'react'
import { useAppStore } from '../store/useAppStore'

export default function InputBox({ onSend, disabled, placeholder }) {
  const textareaRef = useRef(null)
  const fileRef = useRef(null)
  const [text, setText] = useState('')
  const { mode } = useAppStore()

  const placeholderText = placeholder || {
    chat: 'Message Nemotron…',
    document: 'Ask about uploaded documents…',
    code: 'Query project codebase…',
    agent: 'Assign autonomous task…',
  }[mode] || 'Message Nemotron…'

  const handleSubmit = useCallback(() => {
    const msg = text.trim()
    if (!msg || disabled) return
    onSend?.(msg)
    setText('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }, [text, disabled, onSend])

  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }, [handleSubmit])

  const handleInput = useCallback((e) => {
    const ta = e.target
    ta.style.height = 'auto'
    ta.style.height = Math.min(ta.scrollHeight, 200) + 'px'
    setText(ta.value)
  }, [])

  const handleFileAttach = useCallback((e) => {
    const file = e.target.files?.[0]
    if (file) {
      onSend?.('__file__', file)
      e.target.value = ''
    }
  }, [onSend])

  const charCount = text.length
  const isOverLimit = charCount > 30000

  return (
    <div className="input-area" role="search">
      <div className="input-container">
        <div className="input-wrapper">
          <textarea
            ref={textareaRef}
            className="input-textarea"
            placeholder={placeholderText}
            value={text}
            onInput={handleInput}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            rows={1}
            aria-label="Prompt input"
          />
          <div className="input-actions">
            <button
              className="btn-attach"
              onClick={() => fileRef.current?.click()}
              title="Attach file (PDF, TXT, MD, DOCX, CSV, JSON, ZIP, PY, JS, TS)"
              disabled={disabled}
              aria-label="Attach file"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>
              </svg>
            </button>
            <button
              className="btn-send"
              onClick={handleSubmit}
              disabled={disabled || !text.trim() || isOverLimit}
              title="Send prompt (Enter)"
              aria-label="Send prompt"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="12" y1="19" x2="12" y2="5"/><polyline points="5,12 12,5 19,12"/>
              </svg>
            </button>
          </div>
        </div>
        <div className="input-footer">
          <span className="input-hint">
            {mode === 'agent' ? 'Autonomous agent loop — tools enabled' :
             mode === 'document' ? 'RAG workspace — querying active documents' :
             mode === 'code' ? 'Codebase workspace — indexing repository' :
             'Press Enter to submit · Shift+Enter for newline'}
          </span>
          <span className={`char-count ${isOverLimit ? 'over' : ''}`}>
            {charCount > 0 ? `${charCount.toLocaleString()} / 30,000` : ''}
          </span>
        </div>
        <input
          ref={fileRef}
          type="file"
          style={{ display: 'none' }}
          accept=".pdf,.txt,.md,.docx,.csv,.json,.zip,.py,.js,.ts"
          onChange={handleFileAttach}
        />
      </div>
    </div>
  )
}
