async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))

    throw new Error(
      typeof error.detail === 'string'
        ? error.detail
        : `HTTP ${response.status}`
    )
  }

  return response.json()
}

export function checkHealth() {
  return request('/health')
}

export function startCall(language = 'fr') {
  return request('/calls/start', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ language })
  })
}

export function sendAudio(callId, audioBlob) {
  const form = new FormData()

  form.append('audio', audioBlob, 'patient.wav')

  return request(`/calls/${callId}/audio`, {
    method: 'POST',
    body: form
  })
}

export function endCall(callId) {
  return request(`/calls/${callId}`, {
    method: 'DELETE'
  })
}
