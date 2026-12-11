import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import LoginPage from '../../pages/auth/LoginPage.jsx'
import RegisterPage from '../../pages/auth/RegisterPage.jsx'
import { AuthProvider } from './AuthContext.jsx'
import { useAuth } from './useAuth.js'

function jsonResponse(status, body) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) })
}

function Home() {
  const { user, logout } = useAuth()
  return (
    <div>
      <p>home:{user ? user.full_name : 'guest'}</p>
      <button onClick={logout}>logout</button>
    </div>
  )
}

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/dashboard" element={<Home />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

const USER = { id: '1', email: 'asha@example.com', full_name: 'Asha Rao', created_at: '2026-01-01' }

afterEach(() => vi.restoreAllMocks())

describe('authentication pages', () => {
  it('logs in, stores the token and logs out', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      jsonResponse(200, { access_token: 'tok', token_type: 'bearer', expires_in: 3600, user: USER }),
    )
    renderAt('/login')
    await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'codeR2026')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))

    expect(await screen.findByText('home:Asha Rao')).toBeInTheDocument()
    expect(localStorage.getItem('nirnay.accessToken')).toBe('tok')

    await userEvent.click(screen.getByText('logout'))
    expect(screen.getByText('home:guest')).toBeInTheDocument()
    expect(localStorage.getItem('nirnay.accessToken')).toBeNull()
  })

  it('shows the server message for wrong credentials', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      jsonResponse(401, { error: { code: 'invalid_credentials', message: 'Incorrect email or password.' } }),
    )
    renderAt('/login')
    await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'nope12345')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password.')
  })

  it('shows field errors returned by registration', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      jsonResponse(422, {
        error: {
          code: 'validation_error',
          message: 'Some fields are invalid.',
          details: [{ field: 'password', message: 'Value error, Password must contain letters and numbers' }],
        },
      }),
    )
    renderAt('/register')
    await userEvent.type(screen.getByLabelText('Full name'), 'Asha')
    await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'onlyletters')
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Password must contain letters and numbers')).toBeInTheDocument()
    expect(screen.getByLabelText('Password')).toHaveAttribute('aria-invalid', 'true')
  })

  it('clears a stored token the server rejects', async () => {
    localStorage.setItem('nirnay.accessToken', 'expired')
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      jsonResponse(401, { error: { code: 'invalid_token', message: 'expired' } }),
    )
    renderAt('/')
    await waitFor(() => expect(localStorage.getItem('nirnay.accessToken')).toBeNull())
    expect(screen.getByText('home:guest')).toBeInTheDocument()
  })
})
