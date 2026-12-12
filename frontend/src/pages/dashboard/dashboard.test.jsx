import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../features/auth/AuthContext.jsx'
import RequireAuth from '../../features/auth/RequireAuth.jsx'
import DashboardPage from './DashboardPage.jsx'

const USER = { id: '1', email: 'meera@example.com', full_name: 'Meera Iyer', created_at: '2026-01-01' }

function respond(routes) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
    const match = Object.entries(routes).find(([path]) => url.endsWith(path))
    const [status, body] = match ? match[1] : [404, {}]
    return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) })
  })
}

function renderDashboard() {
  return render(
    <MemoryRouter initialEntries={['/dashboard']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<p>login page</p>} />
          <Route
            path="/dashboard"
            element={
              <RequireAuth>
                <DashboardPage />
              </RequireAuth>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

afterEach(() => vi.restoreAllMocks())

describe('dashboard', () => {
  it('redirects signed-out visitors to login', async () => {
    respond({})
    renderDashboard()
    expect(await screen.findByText('login page')).toBeInTheDocument()
  })

  it('shows the user and empty states for a new account', async () => {
    localStorage.setItem('nirnay.accessToken', 'tok')
    respond({
      '/auth/me': [200, USER],
      '/dashboard/summary': [200, { user: USER, customer_type: null, decision_receipts: 0, orders: 0, cart_items: 0 }],
    })
    renderDashboard()
    expect(await screen.findByRole('heading', { name: 'Meera Iyer' })).toBeInTheDocument()
    expect(screen.getByText(/No receipts yet/)).toBeInTheDocument()
    expect(screen.getByText(/No orders yet/)).toBeInTheDocument()
  })

  it('tracks what the customer owns: dates coming up and gaps to check', async () => {
    localStorage.setItem('nirnay.accessToken', 'tok')
    const name = 'Lenovo IdeaPad Slim 5 (16GB)'
    const unknownWarranty = {
      kind: 'warranty',
      label: 'Warranty',
      status: 'unknown',
      ends_on: null,
      days_left: null,
      sources: [],
      note: "No source we hold states the warranty for this laptop. Check the invoice or the brand's support site.",
    }
    const returns = {
      kind: 'returns',
      label: 'Return window',
      status: 'active',
      ends_on: '2026-12-18',
      days_left: 5,
      sources: [],
      note: '',
    }
    respond({
      '/auth/me': [200, USER],
      '/dashboard/summary': [200, { user: USER, customer_type: null, decision_receipts: 1, orders: 1, cart_items: 0 }],
      '/ownership': [
        200,
        {
          laptops: [
            {
              order_id: 'o1',
              variant_id: 'v1',
              name,
              quantity: 1,
              unit_price: '67490.00',
              placed_at: '2026-12-11T18:00:00Z',
              is_sandbox: true,
              coverage: [unknownWarranty, returns],
            },
          ],
          coming_up: [{ order_id: 'o1', name, ...returns, soon: true }],
          open_questions: [{ order_id: 'o1', name, ...unknownWarranty }],
          total_paid: '67490.00',
          any_sandbox: true,
        },
      ],
    })
    renderDashboard()
    expect(await screen.findByRole('heading', { name: 'What you own' })).toBeInTheDocument()
    expect(await screen.findByText(`Return window for ${name} closes in 5 days`)).toBeInTheDocument()
    expect(screen.getByText('Soon')).toBeInTheDocument()
    expect(screen.getByText(/No source we hold states the warranty/)).toBeInTheDocument()
    expect(screen.getByText('Warranty: unknown')).toBeInTheDocument()
    expect(screen.getByText('Return window: until 18 Dec 2026')).toBeInTheDocument()
    expect(screen.getByText(/no warranty or return window is really running/)).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: 'Order details' })[0]).toHaveAttribute('href', '/orders/o1')
  })

  it('shows an error when the summary cannot load', async () => {
    localStorage.setItem('nirnay.accessToken', 'tok')
    respond({
      '/auth/me': [200, USER],
      '/dashboard/summary': [500, { error: { code: 'internal_error', message: 'Something went wrong. Please try again.' } }],
    })
    renderDashboard()
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong')
  })
})
