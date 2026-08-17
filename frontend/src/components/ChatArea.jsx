import React, { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble'
import { useAppStore } from '../store/useAppStore'

const SUGGESTIONS = [
  { label: 'PROSE', text: 'Explain quantum computing in simple terms' },
  { label: 'CODE', text: 'Write a Python function to parse JSON' },
  { label: 'THEORY', text: 'What are the SOLID principles?' },
  { label: 'SEARCH', text: 'How does vector search work?' },
]

export default function ChatArea({ onSuggestion }) {
  const bottomRef = useRef(null)
  const { messages, isStreaming, streamingContent, streamingCitations } = useAppStore()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  const hasMessages = messages.length > 0 || isStreaming

  return (
    <div className="chat-messages" role="log" aria-label="Conversation log">
      <div className="messages-container">
        {!hasMessages ? (
          <div className="chat-welcome">
            <div className="welcome-eyebrow">
              <div className="welcome-dot" />
              <span className="welcome-eyebrow-text">NVIDIA SYSTEM READY</span>
            </div>
            <h1 className="welcome-heading">Nemotron AI Studio</h1>
            <p className="welcome-sub">
              An workspace powered by NVIDIA Nemotron-3-Super-120B. Model loaded. High-density context ready.
            </p>
            <div className="welcome-suggestions" role="group" aria-label="Suggested prompts">
              {SUGGESTIONS.map((s, i) => (
                <button
                  key={i}
                  className="suggestion-card"
                  onClick={() => onSuggestion?.(s.text)}
                  aria-label={`Suggestion: ${s.text}`}
                >
                  <span className="suggestion-label">{s.label}</span>
                  <span className="suggestion-text">{s.text}</span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <MessageBubble key={msg.id || msg.tempId} message={msg} />
            ))}
            {isStreaming && !streamingContent && (
              <div className="thinking-row" role="status" aria-live="polite">
                <div className="message-avatar avatar-ai" aria-hidden="true">N3</div>
                <div className="message-content">
                  <div className="message-meta">
                    <span className="message-role-label">Nemotron</span>
                  </div>
                  <div className="thinking-indicator">
                    <div className="thinking-dots">
                      <div className="thinking-dot" />
                      <div className="thinking-dot" />
                      <div className="thinking-dot" />
                    </div>
                    <span className="thinking-label">Thinking...</span>
                  </div>
                </div>
              </div>
            )}
            {isStreaming && streamingContent && (
              <div className="message-row assistant">
                <div className="message-avatar avatar-ai" aria-hidden="true">N3</div>
                <div className="message-content">
                  <div className="message-meta">
                    <span className="message-role-label">Nemotron</span>
                    <span className="streaming-label">
                      streaming
                      <span className="streaming-cursor" aria-hidden="true" />
                    </span>
                  </div>
                  <div className="message-text markdown-body">
                    <div style={{ whiteSpace: 'pre-wrap' }}>{streamingContent}</div>
                    {streamingCitations.length > 0 && (
                      <div className="citations-bar" style={{ marginTop: 8 }}>
                        {streamingCitations.map((c, i) => (
                          <span key={i} className="citation-badge">
                            {c.document}{c.page ? `, Page ${c.page}` : ''}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
