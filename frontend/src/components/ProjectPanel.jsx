import React, { useCallback, useRef, useState, useEffect } from 'react'
import { useAppStore } from '../store/useAppStore'
import { projectsApi } from '../services/api'

function formatBytes(b) {
  if (!b) return '0 B'
  if (b < 1024) return b + ' B'
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + ' KB'
  return (b / (1024 * 1024)).toFixed(1) + ' MB'
}

function filterTree(tree, query) {
  if (!query) return tree
  const filtered = {}
  for (const [name, value] of Object.entries(tree)) {
    if (value?.type === 'file') {
      if (name.toLowerCase().includes(query.toLowerCase()) || value.path.toLowerCase().includes(query.toLowerCase())) {
        filtered[name] = value
      }
    } else {
      const subTree = filterTree(value, query)
      if (Object.keys(subTree).length > 0) {
        filtered[name] = subTree
      }
    }
  }
  return filtered
}

export default function ProjectPanel() {
  const {
    projects,
    activeProjectId,
    projectTree,
    setProjects,
    setActiveProject,
    setProjectTree,
    selectedFilePath,
    setSelectedFilePath
  } = useAppStore()

  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [viewMode, setViewMode] = useState('tree') // 'tree' | 'viewer'
  const [loadingFile, setLoadingFile] = useState(false)
  const [selectedFileContent, setSelectedFileContent] = useState('')
  const [fileSearchQuery, setFileSearchQuery] = useState('')
  
  const fileRef = useRef(null)

  const handleUpload = useCallback(async (file) => {
    setUploading(true)
    setError(null)
    try {
      const res = await projectsApi.upload(file)
      // Poll until ready
      const pollId = setInterval(async () => {
        try {
          const list = await projectsApi.list()
          setProjects(list.data)
          const p = list.data[0]
          if (p && p.status === 'ready') {
            clearInterval(pollId)
            setActiveProject(p.id)
            const treeRes = await projectsApi.get(p.id)
            setProjectTree(treeRes.data)
          }
        } catch {
          clearInterval(pollId)
        }
      }, 2000)
      setTimeout(() => clearInterval(pollId), 120000)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    }
    setUploading(false)
  }, [setProjects, setActiveProject, setProjectTree])

  const handleFileClick = async (path) => {
    if (!activeProjectId) return
    setSelectedFilePath(path)
    setViewMode('viewer')
    setLoadingFile(true)
    setError(null)
    try {
      const res = await projectsApi.getFile(activeProjectId, path)
      setSelectedFileContent(res.data.content)
    } catch (e) {
      setError(e.response?.data?.detail || e.message || 'Could not load file')
    } finally {
      setLoadingFile(false)
    }
  }

  // Load the selected file content if selectedFilePath changes externally or on panel mount
  useEffect(() => {
    if (selectedFilePath && activeProjectId && viewMode === 'viewer') {
      setLoadingFile(true)
      projectsApi.getFile(activeProjectId, selectedFilePath)
        .then((res) => setSelectedFileContent(res.data.content))
        .catch((e) => setError(e.response?.data?.detail || e.message || 'Could not load file'))
        .finally(() => setLoadingFile(false))
    }
  }, [selectedFilePath, activeProjectId])

  const renderTree = (tree, depth = 0) => {
    if (!tree || typeof tree !== 'object') return null
    return Object.entries(tree).map(([name, value]) => {
      if (value?.type === 'file') {
        const isSelected = selectedFilePath === value.path
        return (
          <div
            key={value.path || name}
            className={`tree-item ${isSelected ? 'active' : ''}`}
            style={{
              paddingLeft: depth * 12,
              background: isSelected ? 'var(--c-accent-dim)' : 'transparent',
              color: isSelected ? 'var(--c-accent)' : undefined
            }}
            onClick={() => handleFileClick(value.path)}
          >
            <span style={{ marginRight: 5, color: isSelected ? 'var(--c-accent)' : 'var(--c-text-3)' }}>
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
                <polyline points="14,2 14,8 20,8"/>
              </svg>
            </span>
            <span>{name}</span>
            <span style={{ color: 'var(--c-text-3)', marginLeft: 6 }}>({formatBytes(value.size)})</span>
            {value.language && <span style={{ color: 'var(--c-accent)', marginLeft: 6, fontSize: 9.5, fontFamily: 'var(--font-mono)' }}>[{value.language.toLowerCase()}]</span>}
          </div>
        )
      }
      return (
        <div key={name}>
          <div className="tree-item dir" style={{ paddingLeft: depth * 12 }}>
            <span style={{ marginRight: 5, color: 'var(--c-accent)' }}>
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
              </svg>
            </span>
            <span>{name}</span>
          </div>
          {renderTree(value, depth + 1)}
        </div>
      )
    })
  }

  const filteredTree = projectTree?.tree ? filterTree(projectTree.tree, fileSearchQuery) : null

  return (
    <div className="side-panel">
      <div className="panel-header">
        <h2 className="panel-title">Code Projects</h2>
      </div>

      <div className="panel-body">
        {viewMode === 'tree' ? (
          <>
            {/* Upload Zone */}
            <div
              className="upload-zone"
              onClick={() => !uploading && fileRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && !uploading && fileRef.current?.click()}
              aria-label="Upload code ZIP or workspace"
            >
              <span className="upload-zone-icon" aria-hidden="true">
                {uploading ? (
                  <span className="spinner" style={{ margin: '0 auto' }} />
                ) : (
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>
                    <polyline points="3.27,6.96 12,12.01 20.73,6.96"/>
                    <line x1="12" y1="22.08" x2="12" y2="12"/>
                  </svg>
                )}
              </span>
              <div className="upload-zone-text">
                {uploading ? 'Analyzing codebase' : 'Upload ZIP or source file'}
              </div>
              <div className="upload-zone-sub">Max 100MB ZIP / Repository</div>
              <input
                ref={fileRef}
                type="file"
                style={{ display: 'none' }}
                accept=".zip,.py,.js,.ts,.jsx,.tsx,.java,.cpp,.c,.cs,.go,.rs"
                onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])}
              />
            </div>

            {error && <div className="error-banner" style={{ marginTop: 10 }}>⚠️ {error}</div>}

            {/* Projects List */}
            {projects.length > 0 && (
              <div className="panel-section" style={{ marginTop: 16 }}>
                <div className="panel-section-label">Active Workspaces</div>
                <div className="file-list" role="list">
                  {projects.map((p) => {
                    const isActive = p.id === activeProjectId
                    return (
                      <div
                        key={p.id}
                        className="file-item"
                        style={{
                          cursor: 'pointer',
                          borderColor: isActive ? 'var(--c-accent-mid)' : undefined,
                          background: isActive ? 'var(--c-accent-dim)' : undefined,
                        }}
                        onClick={async () => {
                          setActiveProject(p.id)
                          const treeRes = await projectsApi.get(p.id)
                          setProjectTree(treeRes.data)
                        }}
                        role="listitem"
                      >
                        <div className="file-item-info">
                          <div className="file-item-name">{p.name}</div>
                          <div className="file-item-meta">
                            {p.file_count} files · {formatBytes(p.total_size)}
                          </div>
                        </div>
                        <span className={`file-status ${p.status}`}>{p.status}</span>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Project Tree */}
            {projectTree?.tree && (
              <div className="panel-section" style={{ marginTop: 16 }}>
                <div className="panel-section-label">File Tree</div>
                <div style={{ marginBottom: 10 }}>
                  <input
                    type="text"
                    placeholder="Search files..."
                    value={fileSearchQuery}
                    onChange={(e) => setFileSearchQuery(e.target.value)}
                    style={{
                      width: '100%',
                      background: 'var(--c-surface-2)',
                      border: '1px solid var(--c-border)',
                      borderRadius: 'var(--r-sm)',
                      color: 'var(--c-text)',
                      padding: '6px 10px',
                      fontSize: 11.5,
                      outline: 'none',
                      fontFamily: 'inherit'
                    }}
                  />
                </div>
                <div className="project-tree">
                  {filteredTree && Object.keys(filteredTree).length > 0 ? (
                    renderTree(filteredTree)
                  ) : (
                    <div style={{ padding: 10, color: 'var(--c-text-3)', fontSize: 11 }}>No files match search</div>
                  )}
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            {/* Code Viewer View */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <button
                  onClick={() => setViewMode('tree')}
                  style={{
                    padding: '4px 8px',
                    fontSize: 11,
                    background: 'var(--c-surface-2)',
                    border: '1px solid var(--c-border)',
                    borderRadius: 'var(--r-xs)',
                    color: 'var(--c-text-2)',
                    cursor: 'pointer',
                    outline: 'none'
                  }}
                >
                  ← Back
                </button>
                <span
                  style={{
                    fontSize: 11,
                    fontFamily: 'var(--font-mono)',
                    color: 'var(--c-text-2)',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    flex: 1
                  }}
                  title={selectedFilePath}
                >
                  {selectedFilePath?.split('/').pop()}
                </span>
              </div>
              
              <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                {loadingFile ? (
                  <div style={{ display: 'flex', justifyContent: 'center', padding: 20 }}>
                    <span className="spinner" />
                  </div>
                ) : error ? (
                  <div className="error-banner">⚠️ {error}</div>
                ) : (
                  <pre
                    style={{
                      background: 'var(--c-code-bg)',
                      border: '1px solid var(--c-code-border)',
                      borderRadius: 'var(--r-sm)',
                      padding: 10,
                      overflow: 'auto',
                      fontSize: 11,
                      fontFamily: 'var(--font-mono)',
                      color: 'var(--c-text)',
                      flex: 1,
                      margin: 0,
                      whiteSpace: 'pre',
                      wordBreak: 'normal',
                      wordWrap: 'normal'
                    }}
                  >
                    <code>{selectedFileContent}</code>
                  </pre>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
