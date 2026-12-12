export function rupees(value) {
  if (value === null || value === undefined) return 'Price not checked'
  return `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
}

export function when(iso) {
  return new Date(iso).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}

export function day(iso) {
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function label(key) {
  return key.replaceAll('_', ' ')
}

export const CHECK_TEXT = { met: 'Met', partly: 'Partly met', not_met: 'Not met', unknown: 'Unknown' }
