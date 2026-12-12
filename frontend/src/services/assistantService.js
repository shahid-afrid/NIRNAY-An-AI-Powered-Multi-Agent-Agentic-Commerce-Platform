import { apiRequest } from './apiClient.js'

export const assistantService = {
  sendMessage: (message, sessionId) =>
    apiRequest('/assistant/intent', { method: 'POST', body: { message, session_id: sessionId ?? null } }),
  getSession: (sessionId) => apiRequest(`/assistant/sessions/${sessionId}`),
  saveRequirements: (sessionId, requirements) =>
    apiRequest(`/assistant/sessions/${sessionId}/requirements`, { method: 'PUT', body: { requirements } }),
  startFromForm: (requirements) => apiRequest('/assistant/sessions', { method: 'POST', body: { requirements } }),
  research: (sessionId) => apiRequest(`/assistant/sessions/${sessionId}/research`, { method: 'POST' }),
  decide: (sessionId, variantIds) =>
    apiRequest(`/assistant/sessions/${sessionId}/decide`, {
      method: 'POST',
      body: { variant_ids: variantIds, selected_variant_id: variantIds[0] },
    }),
}
