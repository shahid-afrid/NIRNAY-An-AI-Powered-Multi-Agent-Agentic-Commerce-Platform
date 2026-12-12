import { apiRequest } from './apiClient.js'

export function getCheckoutSummary(signal) {
  return apiRequest('/checkout/summary', { signal })
}

export function approveCheckout(fingerprint, acknowledgePriceChanges) {
  return apiRequest('/checkout/approve', {
    method: 'POST',
    body: { fingerprint, approve: true, acknowledge_price_changes: acknowledgePriceChanges },
  })
}

export function placeOrder(approvalId, simulateOutcome = 'success') {
  return apiRequest('/checkout/place', {
    method: 'POST',
    body: { approval_id: approvalId, simulate_outcome: simulateOutcome },
  })
}
