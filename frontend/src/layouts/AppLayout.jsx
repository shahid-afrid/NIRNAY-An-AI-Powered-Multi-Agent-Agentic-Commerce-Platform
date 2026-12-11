import ServiceStatus from '../components/ServiceStatus.jsx'
import './AppLayout.css'

export default function AppLayout({ children }) {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="container app-header__inner">
          <span className="brand">
            <span className="brand__mark" aria-hidden="true">N</span>
            NIRNAY
          </span>
          <ServiceStatus />
        </div>
      </header>
      <main className="app-main">{children}</main>
      <footer className="app-footer">
        <div className="container">NIRNAY · Don&apos;t just buy. Know why.</div>
      </footer>
    </div>
  )
}
