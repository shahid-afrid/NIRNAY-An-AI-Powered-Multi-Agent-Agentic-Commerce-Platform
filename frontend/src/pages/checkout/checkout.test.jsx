import { render, screen } from '@testing-library/react'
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
  it('labels the sandbox and shows today’s prices with changes since adding', async () => {
    respond(SUMMARY)
    renderPage()
    expect(await screen.findByRole('heading', { name: 'Review your order' })).toBeInTheDocument()
    expect(screen.getByRole('note')).toHaveTextContent('No real order is placed')
    expect(screen.getByText('+₹2,490')).toHaveClass('checkout__up')
    expect(screen.getByText(/₹2,490 up since you added it/)).toBeInTheDocument()
  })

  it('lists blockers', async () => {
    respond({ ...SUMMARY, blockers: ['Lenovo IdeaPad Slim 5 is sold out in the sandbox store.'] })
    renderPage()
    expect(await screen.findByText(/cannot go ahead yet/)).toBeInTheDocument()
    expect(screen.getByText(/sold out in the sandbox store/)).toBeInTheDocument()
  })
})
