const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

async function detailFrom(response) {
  let detail = `Request failed (${response.status})`
  try {
    const body = await response.json()
    detail = body.detail || body.message || detail
    if (Array.isArray(detail)) detail = detail.map((item) => item.msg).filter(Boolean).join('. ') || `Request failed (${response.status})`
  } catch {
    // Keep a useful status message if the backend returned no JSON body.
  }
  const error = new Error(String(detail))
  error.status = response.status
  throw error
}

function authHeaders(token, headers = {}) {
  return token ? { ...headers, Authorization: `Bearer ${token}` } : headers
}

export async function registerUser(account) {
  const response = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(account),
  })
  if (!response.ok) await detailFrom(response)
  return response.json()
}

export async function loginUser(credentials) {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(credentials),
  })
  if (!response.ok) await detailFrom(response)
  return response.json()
}

export async function logoutUser(token) {
  const response = await fetch(`${API_BASE}/auth/logout`, {
    method: 'POST',
    headers: authHeaders(token),
  })
  if (!response.ok) await detailFrom(response)
}

export async function checkBackend() {
  const response = await fetch(`${API_BASE}/health`)
  if (!response.ok) await detailFrom(response)
  const body = await response.json()
  if (body.status !== 'ok') throw new Error('The document service is not ready.')
  return body
}

export async function uploadDocument(file, token) {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(`${API_BASE}/documents/upload`, { method: 'POST', headers: authHeaders(token), body: form })
  if (!response.ok) await detailFrom(response)
  return response.json()
}

export async function deleteDocument(documentId, token) {
  const response = await fetch(`${API_BASE}/documents/${encodeURIComponent(documentId)}`, {
    method: 'DELETE',
    headers: authHeaders(token),
  })
  if (!response.ok) await detailFrom(response)
  return response.json()
}

export async function* streamQuestion(question, { topK = 5, signal, token } = {}) {
  const response = await fetch(`${API_BASE}/ask/stream`, {
    method: 'POST',
    headers: authHeaders(token, { 'Content-Type': 'application/json', Accept: 'application/x-ndjson' }),
    body: JSON.stringify({ question, top_k: topK }),
    signal,
  })
  if (!response.ok) await detailFrom(response)
  if (!response.body) throw new Error('The browser could not read the streamed response.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (true) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
      const lines = buffer.split(/\r?\n/)
      buffer = lines.pop() || ''
      for (const line of lines) {
        if (!line.trim()) continue
        let event
        try {
          event = JSON.parse(line)
        } catch {
          throw new Error('The document service returned an invalid stream event.')
        }
        if (event.type === 'error') throw new Error(event.message || 'Answer generation failed.')
        yield event
      }
      if (done) break
    }
    if (buffer.trim()) {
      const event = JSON.parse(buffer)
      if (event.type === 'error') throw new Error(event.message || 'Answer generation failed.')
      yield event
    }
  } finally {
    reader.releaseLock()
  }
}
