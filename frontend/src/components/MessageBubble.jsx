import React, { useState, useCallback } from 'react'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeSanitize from 'rehype-sanitize'

function CodeBlock({ node, inline, className, children, ...props }) {
  const [copied, setCopied] = useState(false)
  const match = /language-(\w+)/.exec(className || '')
  const language = match ? match[1] : 'text'
  const code = String(children).replace(/\n$/, '')

  const handleCopy = useCallback(() => {
    navigator.clipboard.writeText(code).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }, [code])

  if (inline) {
    return <code className={className} {...props}>{children}</code>
  }

  return (
    <div className="code-block-wrapper">
      <div className="code-block-header">
        <span className="code-lang">{language}</span>
        <button className={`copy-btn ${copied ? 'copied' : ''}`} onClick={handleCopy}>
          {copied ? 'copied' : 'copy'}
        </button>
      </div>
      <SyntaxHighlighter
        style={oneDark}
        language={language}
        PreTag="div"
        customStyle={{
          margin: 0,
          borderRadius: 0,
          background: 'var(--c-code-bg)',
          fontSize: '12px',
          lineHeight: '1.6',
        }}
        {...props}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  )
}

export default function MessageBubble({ message, isStreaming }) {
  const isUser = message.role === 'user'

  return (
    <div className={`message-row ${message.role}`} role="listitem">
      <div className={`message-avatar ${isUser ? 'avatar-user' : 'avatar-ai'}`} aria-hidden="true">
        {isUser ? 'U' : 'N3'}
      </div>
      <div className="message-content">
        <div className="message-meta">
          <span className="message-role-label">{isUser ? 'User' : 'Nemotron'}</span>
          {isStreaming && (
            <span className="streaming-label">
              typing
              <span className="streaming-cursor" aria-hidden="true" />
            </span>
          )}
        </div>
        {isUser ? (
          <div className="message-text-user">{message.content}</div>
        ) : (
          <div className="markdown-body">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              rehypePlugins={[rehypeSanitize]}
              components={{ code: CodeBlock }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}

        {/* Citations for RAG */}
        {message.citations && message.citations.length > 0 && (
          <div className="citations-bar" role="group" aria-label="Sources cited">
            {message.citations.map((c, i) => (
              <span key={i} className="citation-badge">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: 4 }} aria-hidden="true">
                  <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14,2 14,8 20,8"/>
                </svg>
                {c.document}{c.page ? `, p. ${c.page}` : ''}
              </span>
            ))}
          </div>
        )}

        {/* Files used for code analysis */}
        {message.filesUsed && message.filesUsed.length > 0 && (
          <div className="files-used-bar" role="group" aria-label="Reference context files">
            <span className="files-used-label">context:</span>
            {message.filesUsed.map((f, i) => (
              <span key={i} className="file-badge">{f}</span>
            ))}
          </div>
        )}

        {/* Tool calls display */}
        {message.toolCalls && message.toolCalls.length > 0 && (
          <div style={{ marginTop: 8 }} role="group" aria-label="Tool executions">
            {message.toolCalls.map((tc, i) => (
              <span key={i} className="tool-call-badge">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: 4 }} aria-hidden="true">
                  <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>
                </svg>
                {tc.name}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
