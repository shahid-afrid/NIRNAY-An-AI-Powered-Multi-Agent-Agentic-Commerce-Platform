import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import CartPage from './CartPage.jsx'

const LINE = {
  item_id: 'i1',
  variant_id: 'v1',
  sku: 'LEN-16',
  name: 'Lenovo IdeaPad Slim 5 14IMH9 (Core Ultra 5 / 16GB / 512GB)',
  quantity: 1,
  price_at_add: '65000.00',
  current_price: '67490.00',
  availability: 'in_stock',
  price_changed: true,
  receipt_id: 'r1',
}
const CART = { cart_id: 'c1', items: [LINE], item_count: 1, known_total: '67490.00', unknown_prices: 0 }

function respond(handler) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
    const [status, body] = handler(url, options.method ?? 'GET', options.body ? JSON.parse(options.body) : null)
    return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) })
  })
}

function renderCart() {
  return render(
    <MemoryRouter>
      <CartPage />
    </MemoryRouter>,
  )
}

beforeEach(() => localStorage.setItem('nirnay.accessToken', 'tok'))
afterEach(() => vi.restoreAllMocks())

describe('cart page', () => {
  it('shows each laptop, the price change since adding it and the total', async () => {
    respond(() => [200, CART])
    renderCart()
    expect(await screen.findByRole('heading', { name: LINE.name })).toBeInTheDocument()
    expect(screen.getByText(/₹2,490 more than when you added it \(₹65,000\)/)).toBeInTheDocument()
    expect(screen.getAllByText('₹67,490')).toHaveLength(2)
    expect(screen.getByRole('link', { name: 'Why this laptop' })).toHaveAttribute('href', '/receipts/r1')
  })

  it('changes quantity and removes items through the API', async () => {
    const calls = []
    respond((url, method, body) => {
      calls.push([method, url.split('/api/v1')[1], body])
      if (method === 'PATCH')
        return [200, { ...CART, items: [{ ...LINE, quantity: 2 }], item_count: 2, known_total: '134980.00' }]
      if (method === 'DELETE') return [200, { ...CART, items: [], item_count: 0, known_total: '0' }]
      return [200, CART]
    })
    renderCart()
    fireEvent.change(await screen.findByLabelText(/Quantity/), { target: { value: '2' } })
    expect(await screen.findByText('₹1,34,980')).toBeInTheDocument()
    expect(calls).toContainEqual(['PATCH', '/cart/items/i1', { quantity: 2 }])

    fireEvent.click(screen.getByRole('button', { name: 'Remove' }))
    expect(await screen.findByText(/Your cart is empty/)).toBeInTheDocument()
  })

  it('checks whether the price is a real deal', async () => {
    respond((url) =>
      url.endsWith('/price')
        ? [
            200,
            {
              status: 'above_recent_low',
              note: '₹67,490 at Shop A is ₹6,490 more than the lowest price seen in 90 days (₹61,000).',
            },
          ]
        : [200, CART],
    )
    renderCart()
    fireEvent.click(await screen.findByRole('button', { name: 'Is this a good price?' }))
    const note = await screen.findByText(/more than the lowest price seen in 90 days/)
    expect(note).toHaveClass('cart-line__insight--above_recent_low')
  })

  it('warns when a price has not been checked', async () => {
    respond(() => [
      200,
      { ...CART, items: [{ ...LINE, current_price: null, price_changed: true }], unknown_prices: 1, known_total: '0' },
    ])
    renderCart()
    const line = (await screen.findByRole('heading', { name: LINE.name })).closest('li')
    expect(within(line).getByText('Price not checked')).toBeInTheDocument()
    expect(screen.getByText(/One price has not been checked/)).toBeInTheDocument()
  })
})
