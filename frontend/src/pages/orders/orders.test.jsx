import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import OrderPage from './OrderPage.jsx'
import OrdersPage from './OrdersPage.jsx'

const NAME = 'Lenovo IdeaPad Slim 5 14IMH9 (16GB)'
const SANDBOX_NOTE =
  'This is a sandbox order: nothing was bought from a shop and no money moved, so no warranty or return window is really running.'
const ORDER = {
  id: 'o1',
  status: 'confirmed',
  total_amount: '67490.00',
  currency: 'INR',
  created_at: '2026-12-11T18:00:00Z',
  items: [{ variant_id: 'v1', variant_name_snapshot: NAME, unit_price: '67490.00', quantity: 1 }],
  payment: {
    provider: 'sandbox',
    status: 'succeeded',
    amount: '67490.00',
    reference: 'SBX-ABC123',
    failure_reason: null,
  },
  is_sandbox: true,
}
const OWNERSHIP = {
  order_id: 'o1',
  status: 'confirmed',
  is_sandbox: true,
  placed_at: '2026-12-11T18:00:00Z',
  total_amount: '67490.00',
  currency: 'INR',
  sandbox_note: SANDBOX_NOTE,
  items: [
    {
      variant_id: 'v1',
      name: NAME,
      quantity: 1,
      unit_price: '67490.00',
      coverage: [
        {
          kind: 'warranty',
          label: 'Warranty',
          status: 'active',
          length: '12 months',
          ends_on: '2027-12-11',
          days_left: 365,
          sources: [{ name: 'Lenovo India product page', url: null, status: 'verified', value: '12' }],
          note: 'Warranty of 12 months (Lenovo India product page), counted from the order date, runs until 11 Dec 2027.',
        },
        {
          kind: 'returns',
          label: 'Return window',
          status: 'unknown',
          length: null,
          ends_on: null,
          days_left: null,
          sources: [],
          note: "No source we hold states the return window for this laptop. Check the invoice or the brand's support site.",
        },
      ],
    },
  ],
  timeline: [
    { at: '2026-12-11T18:00:00Z', title: 'Order created', detail: '₹67,490 for 1 item(s)' },
    { at: '2026-12-11T18:00:01Z', title: 'Paid in the sandbox', detail: 'Reference SBX-ABC123. No money moved.' },
  ],
}

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/orders" element={<OrdersPage />} />
        <Route path="/orders/:id" element={<OrderPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

function respond(handler) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
    const body = handler(url, options)
    return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
  })
}

beforeEach(() => localStorage.setItem('nirnay.accessToken', 'tok'))
afterEach(() => vi.restoreAllMocks())

describe('orders', () => {
  it('lists orders and keeps declined attempts apart from confirmed ones', async () => {
    respond(() => [
      { ...ORDER, title: NAME, item_count: 1 },
      { ...ORDER, id: 'o0', status: 'failed', title: NAME, item_count: 1 },
    ])
    renderAt('/orders')
    expect(await screen.findByText('Confirmed')).toBeInTheDocument()
    expect(screen.getByText('Payment declined')).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: new RegExp(NAME.replace(/[()]/g, '.')) })).toHaveLength(2)
    expect(screen.getByText(/no shop received them and no money moved/)).toBeInTheDocument()
  })

  it('says what to do when there are no orders yet', async () => {
    respond(() => [])
    renderAt('/orders')
    expect(await screen.findByText(/No orders yet/)).toBeInTheDocument()
  })

  it('shows cover from sources, unknown cover honestly, and the sandbox note', async () => {
    respond((url) => (url.includes('/ownership/') ? OWNERSHIP : ORDER))
    renderAt('/orders/o1')
    expect(await screen.findByRole('heading', { name: NAME })).toBeInTheDocument()
    expect(screen.getByRole('note')).toHaveTextContent('no money moved')
    expect(screen.getByText('Until 11 Dec 2027 · 365 days left')).toBeInTheDocument()
    expect(screen.getByText('Unknown')).toBeInTheDocument()
    expect(screen.getByText(/No source we hold states the return window/)).toBeInTheDocument()
    expect(screen.getByText('SBX-ABC123')).toBeInTheDocument()
    expect(screen.getByText('Paid in the sandbox')).toBeInTheDocument()
  })

  it('answers a suggested question and says where the answer came from', async () => {
    const asked = []
    respond((url, options) => {
      if (url.endsWith('/questions')) {
        asked.push(JSON.parse(options.body).question)
        return {
          question: 'x',
          answer: 'Warranty of 12 months, until 11 Dec 2027.',
          answer_source: 'template',
          warnings: [],
        }
      }
      return url.includes('/ownership/') ? OWNERSHIP : ORDER
    })
    renderAt('/orders/o1')
    fireEvent.click(await screen.findByRole('button', { name: 'When does my warranty end?' }))
    expect(await screen.findByText('Warranty of 12 months, until 11 Dec 2027.')).toBeInTheDocument()
    expect(screen.getByText('Built from this order record.')).toBeInTheDocument()
    expect(asked).toEqual(['When does my warranty end?'])
  })

  it('does not offer questions or cover for a declined attempt', async () => {
    const failed = { ...OWNERSHIP, status: 'failed', items: [{ ...OWNERSHIP.items[0], coverage: [] }] }
    respond((url) => (url.includes('/ownership/') ? failed : { ...ORDER, status: 'failed' }))
    renderAt('/orders/o1')
    expect(await screen.findByText(/nothing was ordered and nothing covers it/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Ask about this order' })).not.toBeInTheDocument()
    expect(screen.getByText('Attempted')).toBeInTheDocument()
  })
})
