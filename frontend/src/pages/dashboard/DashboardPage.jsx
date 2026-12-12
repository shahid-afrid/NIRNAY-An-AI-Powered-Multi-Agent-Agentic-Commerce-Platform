import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { fetchDashboardSummary } from '../../services/dashboardService.js'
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
    empty: 'No orders yet. Sandbox orders and their ownership details will appear here.',
  },
]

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
    </section>
  )
}
