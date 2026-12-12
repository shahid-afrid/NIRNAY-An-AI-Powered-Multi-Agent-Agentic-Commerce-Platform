import { apiRequest } from './apiClient.js'

export const assistantService = {
  sendMessage: (message, sessionId) =>
    apiRequest('/assistant/intent', { method: 'POST', body: { message, session_id: sessionId ?? null } }),
  getSession: (sessionId) => apiRequest(`/assistant/sessions/${sessionId}`),
  saveRequirements: (sessionId, requirements) =>
    apiRequest(`/assistant/sessions/${sessionId}/requirements`, { method: 'PUT', body: { requirements } }),
}
