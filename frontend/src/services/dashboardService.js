import { apiRequest } from './apiClient.js'

export function fetchDashboardSummary(signal) {
  return apiRequest('/dashboard/summary', { signal })
}
