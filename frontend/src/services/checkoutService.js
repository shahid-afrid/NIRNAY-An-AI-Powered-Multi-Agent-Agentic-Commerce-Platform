import { apiRequest } from './apiClient.js'

export function getCheckoutSummary(signal) {
  return apiRequest('/checkout/summary', { signal })
}
