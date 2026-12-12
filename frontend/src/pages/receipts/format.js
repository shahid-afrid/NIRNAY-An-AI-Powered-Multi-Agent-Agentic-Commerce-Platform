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

// Same wording as SPEC_LABELS in the backend (app/schemas/product.py).
const SPEC_LABELS = {
  processor: 'Processor',
  cpu_cores: 'CPU cores',
  ram_gb: 'Memory',
  ram_type: 'Memory type',
  ram_upgradeable: 'Memory upgradeable',
  storage_gb: 'Storage',
  storage_type: 'Storage type',
  gpu: 'Graphics',
  gpu_vram_gb: 'Graphics memory',
  display_size_in: 'Screen size',
  display_resolution: 'Resolution',
  refresh_rate_hz: 'Refresh rate',
  panel_type: 'Panel',
  battery_wh: 'Battery',
  weight_kg: 'Weight',
  operating_system: 'Operating system',
  listed_price: 'Price',
}

export function specLabel(key) {
  return SPEC_LABELS[key] ?? label(key)
}

export function label(key) {
  return key.replaceAll('_', ' ')
}

export const CHECK_TEXT = { met: 'Met', partly: 'Partly met', not_met: 'Not met', unknown: 'Unknown' }
