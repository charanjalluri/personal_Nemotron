import React, { useState, useEffect } from 'react'
import { gitApi } from '../services/api'

export default function GitPanel() {
  const [repoPath, setRepoPath] = useState('.')
  const [status, setStatus] = useState(null)
  const [diff, setDiff] = useState('')
  const [commits, setCommits] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchGitData = async () => {
    setLoading(true)
    setError(null)
    try {
      const [statusRes, diffRes, logRes] = await Promise.all([
        gitApi.status(repoPath),
        gitApi.diff(repoPath),
        gitApi.log(repoPath),
      ])
      setStatus(statusRes.data)
      setDiff(diffRes.data.diff || '')
      setCommits(logRes.data.commits || [])
    } catch (e) {
      setError(e.response?.data?.detail || 'Git not available or not a git repository')
    }
    setLoading(false)
  }

  useEffect(() => { fetchGitData() }, [])

  const renderDiffLine = (line) => {
    if (line.startsWith('+')) return <span className="diff-add">{line}</span>
    if (line.startsWith('-')) return <span className="diff-remove">{line}</span>
    return <span style={{ color: 'var(--c-text-3)' }}>{line}</span>
  }

  return (
    <div style={{ padding: 24, flex: 1, overflowY: 'auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
        <h1 className="welcome-heading" style={{ fontSize: 20, margin: 0 }}>Git Repository</h1>
        <button className="btn-secondary" style={{ fontSize: 11, padding: '4px 10px' }} onClick={fetchGitData} disabled={loading}>
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {/* Repo Path Input */}
      <div className="form-group">
        <label className="form-label" htmlFor="repo-path-input">Repository Directory</label>
        <input
          id="repo-path-input"
          className="form-input mono"
          placeholder="Repository path (default: current directory)"
          value={repoPath}
          onChange={(e) => setRepoPath(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && fetchGitData()}
        />
      </div>

      {error && <div className="error-banner">⚠️ {error}</div>}

      {status && !status.error && (
        <>
          {/* Status Summary */}
          <div className="git-stats-row">
            <div className="git-stat">
              <div className="git-stat-label">Branch</div>
              <div className="git-stat-value truncate" style={{ fontSize: 11, color: 'var(--c-accent)' }} title={status.branch}>{status.branch}</div>
            </div>
            <div className="git-stat">
              <div className="git-stat-label">Modified</div>
              <div className="git-stat-value" style={{ color: status.modified?.length > 0 ? 'var(--c-warn)' : 'var(--c-text-3)' }}>
                {status.modified?.length || 0}
              </div>
            </div>
            <div className="git-stat">
              <div className="git-stat-label">Staged</div>
              <div className="git-stat-value" style={{ color: status.staged?.length > 0 ? 'var(--c-info)' : 'var(--c-text-3)' }}>
                {status.staged?.length || 0}
              </div>
            </div>
            <div className="git-stat">
              <div className="git-stat-label">Untracked</div>
              <div className="git-stat-value" style={{ color: 'var(--c-text-3)' }}>
                {status.untracked?.length || 0}
              </div>
            </div>
          </div>

          {/* Modified Files */}
          {(status.modified?.length > 0 || status.staged?.length > 0) && (
            <div className="panel-section" style={{ marginBottom: 18 }}>
              <div className="panel-section-label">Changed Files</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {[...new Set([...(status.modified || []), ...(status.staged || [])])].map((f, i) => (
                  <div key={i} style={{ fontFamily: 'var(--font-mono)', fontSize: 11.5, color: 'var(--c-warn)' }}>
                    M {f}
                  </div>
                ))}
                {status.untracked?.slice(0, 5).map((f, i) => (
                  <div key={i} style={{ fontFamily: 'var(--font-mono)', fontSize: 11.5, color: 'var(--c-text-3)' }}>
                    ? {f}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Git Diff */}
          {diff && diff !== 'No changes.' && (
            <div className="panel-section" style={{ marginBottom: 18 }}>
              <div className="panel-section-label">Active Changes (Diff)</div>
              <div className="diff-viewer">
                {diff.split('\n').map((line, i) => (
                  <div key={i}>{renderDiffLine(line)}</div>
                ))}
              </div>
            </div>
          )}

          {/* Recent Commits */}
          {commits.length > 0 && (
            <div className="panel-section">
              <div className="panel-section-label">Recent Commits</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {commits.slice(0, 10).map((c, i) => (
                  <div key={i} style={{ padding: '8px 0', borderBottom: '1px solid var(--c-border-subtle)', display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: 10.5, color: 'var(--c-accent)', flexShrink: 0 }}>{c.hash.slice(0, 7)}</span>
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 12, color: 'var(--c-text)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{c.message}</div>
                      <div style={{ fontSize: 10.5, color: 'var(--c-text-3)', marginTop: 2 }}>{c.author} · {c.date?.slice(0, 10)}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
