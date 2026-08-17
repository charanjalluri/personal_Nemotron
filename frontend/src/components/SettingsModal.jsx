import React, { useState, useEffect } from 'react'
import { settingsApi, conversationsApi } from '../services/api'
import { useAppStore } from '../store/useAppStore'

export default function SettingsModal() {
  const { setSettingsOpen, activeConversationId } = useAppStore()
  const [settings, setSettings] = useState({
    temperature: 0.7,
    top_p: 0.95,
    max_tokens: 4096,
    reasoning_enabled: false,
    reasoning_budget: 1000,
    system_prompt: 'You are a helpful AI assistant powered by NVIDIA Nemotron.',
    model: '',
    api_key_configured: false,
  })
  const [apiStatus, setApiStatus] = useState(null)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)

  useEffect(() => {
    settingsApi.get().then((r) => setSettings(r.data)).catch(() => {})
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await settingsApi.update({
        temperature: settings.temperature,
        top_p: settings.top_p,
        max_tokens: settings.max_tokens,
        reasoning_enabled: settings.reasoning_enabled,
        reasoning_budget: settings.reasoning_budget,
        system_prompt: settings.system_prompt,
        theme: 'dark',
      })
      setSettingsOpen(false)
    } catch (e) {
      alert('Failed to save: ' + e.message)
    }
    setSaving(false)
  }

  const handleTestApi = async () => {
    setTesting(true)
    try {
      const res = await settingsApi.apiStatus()
      setApiStatus(res.data)
    } catch (e) {
      setApiStatus({ status: 'error', message: e.message })
    }
    setTesting(false)
  }

  const handleClearData = async () => {
    if (!window.confirm('Clear ALL conversations and documents? This cannot be undone.')) return
    try {
      await settingsApi.clearData()
      window.location.reload()
    } catch {}
  }

  const handleExport = async (format) => {
    if (!activeConversationId) { alert('No active conversation to export.'); return }
    try {
      const res = await conversationsApi.export(activeConversationId, format)
      const url = URL.createObjectURL(res.data)
      const a = document.createElement('a')
      a.href = url
      a.download = `conversation.${format}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      alert('Export failed: ' + e.message)
    }
  }

  const upd = (key, val) => setSettings((s) => ({ ...s, [key]: val }))

  return (
    <div className="modal-overlay" onClick={() => setSettingsOpen(false)}>
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-labelledby="modal-settings-title">
        <div className="modal-header">
          <span id="modal-settings-title" className="modal-title">Settings</span>
          <button className="btn-icon" onClick={() => setSettingsOpen(false)} aria-label="Close settings">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>
        <div className="modal-body">

          {/* Model Info */}
          <div className="form-group">
            <label className="form-label" htmlFor="model-input">Model Resource</label>
            <div className="status-indicator">
              <span className="model-badge-dot" style={{ background: settings.api_key_configured ? 'var(--c-accent)' : 'var(--c-err)', animation: 'none' }} />
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11.5 }}>{settings.model || 'nvidia/nemotron-3-super-120b-a12b'}</span>
            </div>
          </div>

          {/* API Status */}
          <div className="form-group">
            <div className="form-label">
              <span>API Connection</span>
              <button
                className="btn-secondary"
                style={{ fontSize: 10.5, padding: '3px 8px' }}
                onClick={handleTestApi}
                disabled={testing}
              >
                {testing ? 'Testing connection' : 'Test connection'}
              </button>
            </div>
            {apiStatus && (
              <div className="status-indicator" style={{
                borderColor: apiStatus.status === 'connected' ? 'var(--c-accent-mid)' : 'rgba(224, 82, 82, 0.4)',
              }}>
                <span style={{ fontSize: 11.5 }}>
                  {apiStatus.status === 'connected' ? `Connected to ${apiStatus.model}` : apiStatus.message}
                </span>
              </div>
            )}
            <div style={{ marginTop: 4, fontSize: 10.5, color: 'var(--c-text-3)', fontFamily: 'var(--font-mono)' }}>
              API key is securely configured on backend and never exposed.
            </div>
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid var(--c-border-subtle)', margin: '14px 0' }} />

          {/* Temperature */}
          <div className="form-group">
            <div className="form-label">
              <span>Temperature</span>
              <span className="form-value">{settings.temperature.toFixed(2)}</span>
            </div>
            <input type="range" className="form-range" min="0" max="2" step="0.05"
              value={settings.temperature}
              onChange={(e) => upd('temperature', parseFloat(e.target.value))}
              aria-label="Temperature slider"
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--c-text-3)', marginTop: 2, fontFamily: 'var(--font-mono)' }}>
              <span>Deterministic</span><span>Balanced</span><span>Creative</span>
            </div>
          </div>

          {/* Top P */}
          <div className="form-group">
            <div className="form-label">
              <span>Top P</span>
              <span className="form-value">{settings.top_p.toFixed(2)}</span>
            </div>
            <input type="range" className="form-range" min="0" max="1" step="0.01"
              value={settings.top_p}
              onChange={(e) => upd('top_p', parseFloat(e.target.value))}
              aria-label="Top P slider"
            />
          </div>

          {/* Max Tokens */}
          <div className="form-group">
            <div className="form-label">
              <span>Max Tokens</span>
              <span className="form-value">{settings.max_tokens.toLocaleString()}</span>
            </div>
            <input type="range" className="form-range" min="256" max="32768" step="256"
              value={settings.max_tokens}
              onChange={(e) => upd('max_tokens', parseInt(e.target.value))}
              aria-label="Max Tokens slider"
            />
          </div>

          {/* System Prompt */}
          <div className="form-group">
            <label className="form-label" htmlFor="sys-prompt">System Instructions</label>
            <textarea
              id="sys-prompt"
              className="form-input form-textarea"
              value={settings.system_prompt}
              onChange={(e) => upd('system_prompt', e.target.value)}
              rows={3}
            />
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid var(--c-border-subtle)', margin: '14px 0' }} />

          {/* Export */}
          <div className="form-group">
            <div className="form-label">Export Current Thread</div>
            <div style={{ display: 'flex', gap: 4 }}>
              {['txt', 'md', 'json', 'pdf'].map((fmt) => (
                <button
                  key={fmt}
                  className="btn-secondary"
                  style={{ fontSize: 10.5, padding: '4px 10px', fontFamily: 'var(--font-mono)' }}
                  onClick={() => handleExport(fmt)}
                >
                  .{fmt}
                </button>
              ))}
            </div>
          </div>

          {/* Danger Zone */}
          <div className="form-group">
            <div className="form-label" style={{ color: 'var(--c-err)' }}>Danger Zone</div>
            <button className="btn-danger" onClick={handleClearData} style={{ width: '100%' }}>
              Clear database (conversations + documents)
            </button>
          </div>
        </div>

        <div className="modal-footer">
          <button className="btn-secondary" onClick={() => setSettingsOpen(false)}>Cancel</button>
          <button className="btn-primary" onClick={handleSave} disabled={saving}>
            {saving ? 'Saving...' : 'Save Settings'}
          </button>
        </div>
      </div>
    </div>
  )
}
