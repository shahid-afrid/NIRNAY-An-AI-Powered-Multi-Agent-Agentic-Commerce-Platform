import { apiRequest } from './apiClient.js'

export const authService = {
  register: (data) => apiRequest('/auth/register', { method: 'POST', body: data, auth: false }),
  login: (data) => apiRequest('/auth/login', { method: 'POST', body: data, auth: false }),
  me: (signal) => apiRequest('/auth/me', { signal }),
}
