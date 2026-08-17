import React, { useCallback, useRef, useState } from 'react'
import { useAppStore } from '../store/useAppStore'
import { documentsApi } from '../services/api'

function formatBytes(b) {
  if (b < 1024) return b + ' B'
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + ' KB'
  return (b / (1024 * 1024)).toFixed(1) + ' MB'
}

export default function DocumentPanel() {
  const { documents, addDocument, removeDocument, updateDocument, toggleDocumentSelection, selectedDocumentIds } = useAppStore()
  const [dragOver, setDragOver] = useState(false)
  const [uploading, setUploading] = useState(false)
  const fileRef = useRef(null)

  const handleUpload = useCallback(async (file) => {
    const allowed = ['pdf', 'txt', 'md', 'docx', 'csv', 'json']
    const ext = file.name.split('.').pop().toLowerCase()
    if (!allowed.includes(ext)) {
      alert(`Unsupported file type: .${ext}\nAllowed: ${allowed.join(', ')}`)
      return
    }
    if (file.size > 50 * 1024 * 1024) {
      alert('File too large. Max 50MB.')
      return
    }
    setUploading(true)
    try {
      const res = await documentsApi.upload(file)
      addDocument(res.data)
      // Poll for status
      const pollId = setInterval(async () => {
        try {
          const statusRes = await documentsApi.get(res.data.id)
          const doc = statusRes.data
          updateDocument(doc.id, doc)
          if (doc.status !== 'processing') clearInterval(pollId)
        } catch {
          clearInterval(pollId)
        }
      }, 2000)
      setTimeout(() => clearInterval(pollId), 60000)
    } catch (e) {
      alert('Upload failed: ' + (e.response?.data?.detail || e.message))
    }
    setUploading(false)
  }, [addDocument, updateDocument])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) handleUpload(file)
  }, [handleUpload])

  const handleDelete = useCallback(async (id) => {
    try {
      await documentsApi.delete(id)
      removeDocument(id)
    } catch {}
  }, [removeDocument])

  return (
    <div className="side-panel">
      <div className="panel-header">
        <h2 className="panel-title">Document Library</h2>
      </div>

      <div className="panel-body">
        {/* Upload Zone */}
        <div
          className={`upload-zone ${dragOver ? 'drag-over' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => !uploading && fileRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && !uploading && fileRef.current?.click()}
          aria-label="Upload document"
        >
          <span className="upload-zone-icon" aria-hidden="true">
            {uploading ? (
              <span className="spinner" style={{ margin: '0 auto' }} />
            ) : (
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17,8 12,3 7,8"/><line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
            )}
          </span>
          <div className="upload-zone-text">
            {uploading ? 'Processing document' : 'Drop documents or browse'}
          </div>
          <div className="upload-zone-sub">PDF, TXT, MD, DOCX, CSV, JSON</div>
          <input
            ref={fileRef}
            type="file"
            style={{ display: 'none' }}
            accept=".pdf,.txt,.md,.docx,.csv,.json"
            onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])}
          />
        </div>

        {/* Document List */}
        {documents.length > 0 && (
          <div className="panel-section" style={{ marginTop: 16 }}>
            <div className="panel-section-label">Active Documents</div>
            <div className="file-list" role="list">
              {documents.map((doc) => {
                const isSelected = selectedDocumentIds.includes(doc.id)
                return (
                  <div
                    key={doc.id}
                    className="file-item"
                    style={{
                      cursor: 'pointer',
                      borderColor: isSelected ? 'var(--c-accent-mid)' : undefined,
                      background: isSelected ? 'var(--c-accent-dim)' : undefined,
                    }}
                    onClick={() => doc.status === 'ready' && toggleDocumentSelection(doc.id)}
                    role="listitem"
                  >
                    <div className="file-item-info">
                      <div className="file-item-name" title={doc.original_name}>{doc.original_name}</div>
                      <div className="file-item-meta">
                        {formatBytes(doc.file_size)}
                        {doc.page_count > 0 && ` · ${doc.page_count} pages`}
                      </div>
                    </div>
                    <span className={`file-status ${doc.status}`}>
                      {doc.status}
                    </span>
                    <button
                      className="btn-remove"
                      onClick={(e) => { e.stopPropagation(); handleDelete(doc.id) }}
                      title="Delete document"
                      aria-label={`Delete ${doc.original_name}`}
                    >
                      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
                      </svg>
                    </button>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {selectedDocumentIds.length > 0 && (
          <div style={{ marginTop: 12, padding: '8px 10px', background: 'var(--c-accent-dim)', border: '1px solid var(--c-accent-mid)', borderRadius: 'var(--r-sm)', fontSize: 11.5, color: 'var(--c-accent)', fontFamily: 'var(--font-mono)' }}>
            Selected: {selectedDocumentIds.length} file(s) active in RAG context.
          </div>
        )}

        {documents.length === 0 && (
          <div style={{ marginTop: 24, textAlign: 'center', color: 'var(--c-text-3)', fontSize: 11.5, fontFamily: 'var(--font-mono)' }}>
            No documents indexed. Upload files to enable RAG.
          </div>
        )}
      </div>
    </div>
  )
}
