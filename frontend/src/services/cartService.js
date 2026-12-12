import { apiRequest } from './apiClient.js'

export function getCart(signal) {
  return apiRequest('/cart', { signal })
}

export function addToCart(variantId, receiptId = null) {
  return apiRequest('/cart/items', { method: 'POST', body: { variant_id: variantId, receipt_id: receiptId } })
}

export function setQuantity(itemId, quantity) {
  return apiRequest(`/cart/items/${encodeURIComponent(itemId)}`, { method: 'PATCH', body: { quantity } })
}

export function removeItem(itemId) {
  return apiRequest(`/cart/items/${encodeURIComponent(itemId)}`, { method: 'DELETE' })
}

export function checkPrice(itemId) {
  return apiRequest(`/cart/items/${encodeURIComponent(itemId)}/price`)
}
