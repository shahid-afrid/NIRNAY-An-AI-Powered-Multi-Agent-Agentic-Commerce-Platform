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
