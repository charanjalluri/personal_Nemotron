/**
 * SSE streaming handler.
 * Connects to /api/chat/stream and returns chunks via callbacks.
 */
export function streamChat({ message, conversationId, mode, documentIds, onToken, onStart, onDone, onError, onCitations }) {
  const body = JSON.stringify({
    message,
    conversation_id: conversationId || null,
    mode: mode || 'chat',
    document_ids: documentIds || null,
    stream: true,
  })

  // Use fetch for SSE (EventSource doesn't support POST)
  const controller = new AbortController()

  fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body,
    signal: controller.signal,
  }).then(async (response) => {
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Stream failed' }))
      onError?.(err.detail || 'Stream request failed')
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    const processLine = (line) => {
      if (!line.startsWith('data: ')) return
      const raw = line.slice(6).trim()
      if (!raw) return
      try {
        const event = JSON.parse(raw)
        switch (event.type) {
          case 'start':
            onStart?.(event.conversation_id)
            break
          case 'token':
            onToken?.(event.content)
            break
          case 'citations':
            onCitations?.(event.citations)
            break
          case 'done':
            onDone?.(event.conversation_id)
            break
          case 'error':
            onError?.(event.message)
            break
        }
      } catch (e) {
        // ignore parse errors
      }
    }

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      lines.forEach(processLine)
    }
    // Process remaining buffer
    if (buffer) processLine(buffer)
  }).catch((err) => {
    if (err.name !== 'AbortError') {
      onError?.(err.message || 'Connection failed')
    }
  })

  return controller // Return controller so caller can abort
}
