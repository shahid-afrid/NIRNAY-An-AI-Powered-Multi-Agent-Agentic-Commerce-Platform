import { Link, NavLink } from 'react-router-dom'
import ServiceStatus from '../components/ServiceStatus.jsx'
import { useAuth } from '../features/auth/useAuth.js'
import './AppLayout.css'

function AccountNav() {
  const { user, status, logout } = useAuth()
  if (status === 'checking') return null
  if (user) {
    return (
      <nav className="app-nav" aria-label="Account">
        <NavLink className="app-nav__link" to="/assistant">
          Find a laptop
        </NavLink>
        <NavLink className="app-nav__link" to="/dashboard">
          Dashboard
        </NavLink>
        <NavLink className="app-nav__link" to="/cart">
          Cart
        </NavLink>
        <NavLink className="app-nav__link" to="/orders">
          Orders
        </NavLink>
        <button type="button" className="btn btn--secondary app-nav__logout" onClick={logout}>
          Log out
        </button>
      </nav>
    )
  }
  return (
    <nav className="app-nav" aria-label="Account">
      <Link className="btn btn--ghost" to="/login">
        Log in
      </Link>
      <Link className="btn btn--primary" to="/register">
        Create account
      </Link>
    </nav>
  )
}

export default function AppLayout({ children }) {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="container app-header__inner">
          <Link to="/" className="brand">
            <span className="brand__mark" aria-hidden="true">N</span>
            NIRNAY
          </Link>
          <div className="app-header__right">
            <ServiceStatus />
            <AccountNav />
          </div>
        </div>
      </header>
      <main className="app-main">{children}</main>
      <footer className="app-footer">
        <div className="container">NIRNAY · Don&apos;t just buy. Know why.</div>
      </footer>
    </div>
  )
}
