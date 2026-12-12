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

// One key per payment attempt. Sending the same key again (after a dropped connection, say) returns the
// order from the first request instead of charging twice.
export function newAttemptKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
}

export function placeOrder(approvalId, simulateOutcome = 'success', attemptKey = newAttemptKey()) {
  return apiRequest('/checkout/place', {
    method: 'POST',
    headers: { 'Idempotency-Key': attemptKey },
    body: { approval_id: approvalId, simulate_outcome: simulateOutcome },
  })
}
