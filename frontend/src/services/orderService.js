import { apiRequest } from './apiClient.js'

export function listOrders(signal) {
  return apiRequest('/orders', { signal })
}

export function getOrder(id, signal) {
  return apiRequest(`/orders/${id}`, { signal })
}

export function getOwnership(id, signal) {
  return apiRequest(`/ownership/orders/${id}`, { signal })
}

export function askAboutOrder(id, question) {
  return apiRequest(`/ownership/orders/${id}/questions`, { method: 'POST', body: { question } })
}

export function getOwnershipOverview(signal) {
  return apiRequest('/ownership', { signal })
}
