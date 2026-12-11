import { apiRequest } from './apiClient.js'

export function fetchHealth(signal) {
  return apiRequest('/health', { signal })
}
