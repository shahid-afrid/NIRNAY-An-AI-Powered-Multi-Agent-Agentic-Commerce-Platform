import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { fetchDashboardSummary } from '../../services/dashboardService.js'
import { getOwnershipOverview } from '../../services/orderService.js'
import { COVER_TEXT } from '../orders/cover.js'
import { day, rupees } from '../receipts/format.js'
import './DashboardPage.css'

const SECTIONS = [
  {
    key: 'decision_receipts',
    title: 'Decision receipts',
    empty: 'No receipts yet. Each time NIRNAY gives you a verdict, its receipt is saved here so you can come back to it.',
    link: { to: '/receipts', text: 'View receipts' },
  },
  {
    key: 'cart_items',
    title: 'In your cart',
    empty: 'Your cart is empty. Laptops you choose after a decision will wait here.',
    link: { to: '/cart', text: 'View cart' },
  },
  {
    key: 'orders',
    title: 'Orders',
    empty: 'No orders yet. Sandbox orders, with their warranty and return dates, will appear here.',
    link: { to: '/orders', text: 'View orders' },
  },
]

function inDays(days) {
  if (days === 0) return 'today'
  if (days === 1) return 'tomorrow'
  return `in ${days} days`
}

function coverText(cover) {
  if (cover.status === 'active') return `until ${day(cover.ends_on)}`
  if (cover.status === 'ended') return `ended ${day(cover.ends_on)}`
  if (cover.status === 'unconfirmed' && cover.ends_on) return `until ${day(cover.ends_on)}, not confirmed`
  return COVER_TEXT[cover.status].toLowerCase()
}

function Ownership() {
  const [overview, setOverview] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getOwnershipOverview(controller.signal)
      .then(setOverview)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  return (
    <section className="ownership" aria-labelledby="ownership-title">
      <h2 id="ownership-title">What you own</h2>
      {error && <Alert>{error}</Alert>}
      {!error && !overview && (
        <p className="page-loading" role="status">
          Loading what you own…
        </p>
      )}
      {overview && overview.any_sandbox && (
        <p className="ownership__note">
          Sandbox orders: no warranty or return window is really running. The dates show how NIRNAY tracks them.
        </p>
      )}
      {overview && overview.laptops.length === 0 && (
        <p className="dashboard__empty">
          Nothing owned yet: a declined payment buys nothing. After a confirmed sandbox checkout, each laptop&apos;s
          warranty and return dates are tracked here.
        </p>
      )}
      {overview && overview.coming_up.length > 0 && (
        <div className="ownership__block">
          <h3>Coming up</h3>
          <ol className="deadlines">
            {overview.coming_up.map((d) => (
              <li key={`${d.order_id}-${d.name}-${d.kind}`} className={`deadline${d.soon ? ' deadline--soon' : ''}`}>
                <time dateTime={d.ends_on}>{day(d.ends_on)}</time>
                <span>
                  {d.label} for {d.name} {d.kind === 'returns' ? 'closes' : 'ends'} {inDays(d.days_left)}
                  {d.status === 'unconfirmed' && ' (source not verified)'}
                </span>
                {d.soon && <span className="deadline__tag">Soon</span>}
              </li>
            ))}
          </ol>
        </div>
      )}
      {overview && overview.open_questions.length > 0 && (
        <div className="ownership__block">
          <h3>Check these</h3>
          <ul className="open-questions">
            {overview.open_questions.map((q) => (
              <li key={`${q.order_id}-${q.name}-${q.kind}`}>
                <span>
                  <strong>{q.label}</strong> for {q.name}: {q.note}
                </span>
                <Link to={`/orders/${q.order_id}`}>Order details</Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      {overview && overview.laptops.length > 0 && (
        <div className="ownership__block">
          <h3>Your laptops</h3>
          <ul className="owned">
            {overview.laptops.map((laptop) => (
              <li key={`${laptop.order_id}-${laptop.variant_id}`} className="owned__card">
                <strong className="owned__name">{laptop.name}</strong>
                <span className="owned__meta">
                  Ordered {day(laptop.placed_at)} · {rupees(laptop.unit_price)}
                  {laptop.quantity > 1 && ` × ${laptop.quantity}`}
                </span>
                <ul className="owned__cover">
                  {laptop.coverage.map((cover) => (
                    <li key={cover.kind} className={`owned__chip owned__chip--${cover.status}`}>
                      {cover.label}: {coverText(cover)}
                    </li>
                  ))}
                </ul>
                <Link to={`/orders/${laptop.order_id}`}>Order details</Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

export default function DashboardPage() {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    fetchDashboardSummary(controller.signal)
      .then(setSummary)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  if (error) {
    return (
      <section className="dashboard container">
        <Alert>{error}</Alert>
      </section>
    )
  }

  if (!summary) {
    return (
      <p className="container page-loading" role="status">
        Loading your dashboard…
      </p>
    )
  }

  return (
    <section className="dashboard container">
      <header className="dashboard__header">
        <div>
          <h1>{summary.user.full_name}</h1>
          <p className="dashboard__meta">{summary.user.email}</p>
        </div>
        <Link className="btn btn--primary" to="/assistant">
          Find a laptop
        </Link>
      </header>
      <dl className="dashboard__ledger">
        {SECTIONS.map((section) => (
          <div key={section.key} className="dashboard__entry">
            <dt>{section.title}</dt>
            <dd className="num dashboard__count">{summary[section.key]}</dd>
            {summary[section.key] === 0 && <dd className="dashboard__empty">{section.empty}</dd>}
            {summary[section.key] > 0 && section.link && (
              <dd>
                <Link to={section.link.to}>{section.link.text}</Link>
              </dd>
            )}
          </div>
        ))}
      </dl>
      {summary.orders > 0 && <Ownership />}
    </section>
  )
}
