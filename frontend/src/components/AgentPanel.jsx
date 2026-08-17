import React from 'react'
import { useAppStore } from '../store/useAppStore'

export default function AgentPanel({ onAgentResponse }) {
  const { activeConversationId, activeProjectId, projects, proposals, setProposals } = useAppStore()
  const activeProject = projects.find((p) => p.id === activeProjectId)

  const handleApply = async (proposal) => {
    if (!activeProjectId || !activeConversationId) return
    try {
      const params = new URLSearchParams({
        project_id: activeProjectId,
        file_path: proposal.path,
        conversation_id: activeConversationId,
      })
      await fetch(`/api/agent/apply?${params}`, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain' },
        body: proposal.new_content,
      })
      setProposals((prev) => prev.filter((p) => p !== proposal))
      onAgentResponse?.(`✅ Applied change to ${proposal.path}`)
    } catch (e) {
      alert('Failed to apply: ' + e.message)
    }
  }

  return (
    <div className="side-panel">
      <div className="panel-header">
        <h2 className="panel-title">Agent Control</h2>
      </div>

      <div className="panel-body">
        {/* Project Context */}
        <div className="panel-section">
          <div className="panel-section-label">Active Project</div>
          {activeProject ? (
            <div className="file-item">
              <span style={{ color: 'var(--c-accent)', display: 'flex', alignItems: 'center' }}>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                </svg>
              </span>
              <div className="file-item-info">
                <div className="file-item-name">{activeProject.name}</div>
                <div className="file-item-meta">{activeProject.file_count} files indexed</div>
              </div>
            </div>
          ) : (
            <div style={{ padding: '8px 10px', background: 'var(--c-surface-2)', border: '1px solid var(--c-border)', borderRadius: 'var(--r-sm)', fontSize: 11.5, color: 'var(--c-text-3)', fontFamily: 'var(--font-mono)' }}>
              No project loaded. Upload project files in Code mode.
            </div>
          )}
        </div>

        {/* Instructions */}
        <div className="panel-section" style={{ padding: '10px 12px', background: 'var(--c-accent-dim)', border: '1px solid var(--c-accent-mid)', borderRadius: 'var(--r-sm)', fontSize: 11.5, color: 'var(--c-text-2)', lineHeight: 1.6 }}>
          <strong style={{ color: 'var(--c-accent)', fontFamily: 'var(--font-mono)', fontSize: 11, display: 'block', marginBottom: 4 }}>AGENT CAPABILITIES</strong>
          The agent operates inside a plan-execution loop:
          <ol style={{ paddingLeft: 16, marginTop: 4 }}>
            <li>Generates execution plan</li>
            <li>Inspects files with tools</li>
            <li>Identifies logic & security issues</li>
            <li>Requests file change approvals</li>
          </ol>
        </div>

        {/* Pending Proposals */}
        {proposals.length > 0 && (
          <div className="panel-section">
            <div className="panel-section-label" style={{ color: 'var(--c-warn)' }}>Pending Approvals</div>
            {proposals.map((proposal, i) => (
              <div key={i} className="proposal-card">
                <div className="proposal-title">Change Proposal</div>
                <div className="proposal-path">{proposal.path}</div>
                <div className="proposal-reason">{proposal.reason}</div>
                <div style={{ marginBottom: 10 }}>
                  <div style={{ fontSize: 10.5, color: 'var(--c-text-3)', marginBottom: 4, fontFamily: 'var(--font-mono)' }}>PREVIEW</div>
                  <pre style={{
                    background: 'var(--c-code-bg)',
                    padding: '6px 8px',
                    borderRadius: 'var(--r-xs)',
                    fontSize: 10.5,
                    fontFamily: 'var(--font-mono)',
                    color: 'var(--c-text-2)',
                    maxHeight: 120,
                    overflow: 'auto',
                    border: '1px solid var(--c-code-border)',
                  }}>
                    {proposal.new_content?.slice(0, 500)}
                    {proposal.new_content?.length > 500 ? '\n...(truncated)' : ''}
                  </pre>
                </div>
                <div className="proposal-actions">
                  <button className="btn-approve" onClick={() => handleApply(proposal)}>Approve & Apply</button>
                  <button className="btn-reject" onClick={() => setProposals((prev) => prev.filter((p) => p !== proposal))}>Reject</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
