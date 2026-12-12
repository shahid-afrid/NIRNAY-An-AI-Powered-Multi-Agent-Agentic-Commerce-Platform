import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import CheckoutPage from './CheckoutPage.jsx'

const SUMMARY = {
  lines: [
    {
      variant_id: 'v1',
      sku: 'LEN-16',
      name: 'Lenovo IdeaPad Slim 5 (Core Ultra 5 / 16GB / 512GB)',
      quantity: 1,
      unit_price: '67490.00',
      price_at_add: '65000.00',
      price_change: '2490.00',
      line_total: '67490.00',
      availability: 'in_stock',
    },
  ],
  total: '67490.00',
  currency: 'INR',
  blockers: [],
  notices: [
    'Lenovo IdeaPad Slim 5 (Core Ultra 5 / 16GB / 512GB) is ₹2,490 up since you added it (₹65,000 to ₹67,490).',
  ],
  requires_acknowledgement: true,
  fingerprint: 'abc',
  is_sandbox: true,
  sandbox_notice: 'This is a sandbox checkout. No real order is placed with any shop and no money moves.',
}

function respond(body, status = 200) {
  return vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue({ ok: status < 400, status, json: () => Promise.resolve(body) })
}

function renderPage() {
  return render(
    <MemoryRouter>
      <CheckoutPage />
    </MemoryRouter>,
  )
}

beforeEach(() => localStorage.setItem('nirnay.accessToken', 'tok'))
afterEach(() => vi.restoreAllMocks())

describe('checkout review', () => {
  it('labels the sandbox and shows the prices on record with changes since adding', async () => {
    respond(SUMMARY)
    renderPage()
    expect(await screen.findByRole('heading', { name: 'Review your order' })).toBeInTheDocument()
    expect(screen.getByRole('note')).toHaveTextContent('No real order is placed')
    expect(screen.getByRole('columnheader', { name: 'Price on record' })).toBeInTheDocument()
    expect(screen.getByText('+₹2,490')).toHaveClass('checkout__up')
    expect(screen.getByText(/₹2,490 up since you added it/)).toBeInTheDocument()
  })

  it('lists blockers', async () => {
    respond({ ...SUMMARY, blockers: ['Lenovo IdeaPad Slim 5 is sold out in the sandbox store.'] })
    renderPage()
    expect(await screen.findByText(/cannot go ahead yet/)).toBeInTheDocument()
    expect(screen.getByText(/sold out in the sandbox store/)).toBeInTheDocument()
  })

  it('needs the price changes acknowledged, then approves without paying', async () => {
    const calls = []
    vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
      calls.push([options.method ?? 'GET', url.split('/api/v1')[1], options.body ? JSON.parse(options.body) : null])
      const body = url.endsWith('/approve')
        ? { approval_id: 'a1', total: '67490.00', expires_at: '2026-12-11T19:15:00Z', is_sandbox: true }
        : SUMMARY
      return Promise.resolve({
        ok: true,
        status: url.endsWith('/approve') ? 201 : 200,
        json: () => Promise.resolve(body),
      })
    })
    renderPage()
    const button = await screen.findByRole('button', { name: 'Approve sandbox order of ₹67,490' })
    expect(button).toBeDisabled()
    fireEvent.click(screen.getByLabelText(/I have seen the price changes/))
    fireEvent.click(button)
    expect(await screen.findByRole('status')).toHaveTextContent('Nothing has been paid')
    expect(calls).toContainEqual([
      'POST',
      '/checkout/approve',
      { fingerprint: 'abc', approve: true, acknowledge_price_changes: true },
    ])
  })

  it('reloads the summary when it changed since it was reviewed', async () => {
    let summaries = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
      if (url.endsWith('/approve')) {
        const error = { code: 'summary_changed', message: 'Prices or items changed since you reviewed this order.' }
        return Promise.resolve({ ok: false, status: 409, json: () => Promise.resolve({ error }) })
      }
      summaries += 1
      const body = { ...SUMMARY, requires_acknowledgement: false, fingerprint: `f${summaries}` }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
    })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Approve sandbox order/ }))
    expect(await screen.findByText(/changed since you reviewed/)).toBeInTheDocument()
    expect(summaries).toBe(2)
  })

  it('pays in the sandbox and shows a declined payment honestly', async () => {
    let attempt = 0
    const keys = []
    vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
      let body = { ...SUMMARY, requires_acknowledgement: false }
      if (url.endsWith('/approve')) body = { approval_id: 'a1', total: '67490.00', expires_at: '2026-12-11T19:15:00Z' }
      if (url.endsWith('/place')) {
        attempt += 1
        keys.push(options.headers['Idempotency-Key'])
        const outcome = JSON.parse(options.body).simulate_outcome
        body =
          outcome === 'decline'
            ? {
                status: 'failed',
                payment: { reference: 'SBX-1', failure_reason: 'Declined by the sandbox (simulated). No money moved.' },
              }
            : { status: 'confirmed', payment: { reference: 'SBX-ABC123' }, sandbox_notice: SUMMARY.sandbox_notice }
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
    })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Approve sandbox order/ }))
    fireEvent.click(await screen.findByLabelText(/Simulate a declined payment/))
    fireEvent.click(screen.getByRole('button', { name: 'Pay ₹67,490 in sandbox' }))
    expect(await screen.findByText(/Declined by the sandbox \(simulated\)/)).toBeInTheDocument()
    expect(screen.getByText(/Your cart is unchanged/)).toBeInTheDocument()

    fireEvent.click(screen.getByLabelText(/Simulate a declined payment/))
    fireEvent.click(screen.getByRole('button', { name: 'Pay ₹67,490 in sandbox' }))
    expect(await screen.findByRole('heading', { name: 'Sandbox order confirmed' })).toBeInTheDocument()
    expect(screen.getByText('SBX-ABC123')).toBeInTheDocument()
    expect(attempt).toBe(2)
    expect(keys[0]).toMatch(/^[0-9a-f]{32}$/)
    expect(keys[1]).not.toBe(keys[0])
  })

  it('retries a payment that lost its connection with the same key, so it cannot charge twice', async () => {
    const keys = []
    vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
      let body = { ...SUMMARY, requires_acknowledgement: false }
      if (url.endsWith('/approve')) body = { approval_id: 'a1', total: '67490.00', expires_at: '2026-12-11T19:15:00Z' }
      if (url.endsWith('/place')) {
        keys.push(options.headers['Idempotency-Key'])
        if (keys.length === 1) return Promise.reject(new TypeError('Failed to fetch'))
        body = { status: 'confirmed', payment: { reference: 'SBX-ABC123' }, sandbox_notice: SUMMARY.sandbox_notice }
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
    })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Approve sandbox order/ }))
    fireEvent.click(await screen.findByRole('button', { name: 'Pay ₹67,490 in sandbox' }))
    expect(await screen.findByText(/Cannot reach the NIRNAY server/)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Pay ₹67,490 in sandbox' }))
    expect(await screen.findByRole('heading', { name: 'Sandbox order confirmed' })).toBeInTheDocument()
    expect(keys).toHaveLength(2)
    expect(keys[1]).toBe(keys[0])
  })
})
