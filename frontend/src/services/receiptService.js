import { apiRequest } from './apiClient.js'

export function listReceipts(signal) {
  return apiRequest('/receipts', { signal })
}

export function getReceipt(id, signal) {
  return apiRequest(`/receipts/${encodeURIComponent(id)}`, { signal })
}
