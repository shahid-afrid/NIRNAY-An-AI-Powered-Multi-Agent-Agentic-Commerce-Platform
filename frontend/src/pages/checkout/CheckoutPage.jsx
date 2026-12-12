import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { getCheckoutSummary } from '../../services/checkoutService.js'
import { rupees } from '../receipts/format.js'
import './CheckoutPage.css'

function Change({ line }) {
  const value = line.price_change
  if (line.unit_price === null || line.price_at_add === null) return <span className="checkout__muted">—</span>
  if (value === null || Number(value) === 0) return <span className="checkout__muted">No change</span>
  const up = Number(value) > 0
  return (
    <span className={up ? 'checkout__up' : 'checkout__down'}>
      {up ? '+' : '−'}
      {rupees(Math.abs(Number(value)))}
    </span>
  )
}

export default function CheckoutPage() {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getCheckoutSummary(controller.signal)
      .then(setSummary)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  if (error) {
    return (
      <section className="checkout container">
        <Alert>{error}</Alert>
      </section>
    )
  }
  if (!summary) {
    return (
      <p className="container page-loading" role="status">
        Checking today&apos;s prices and stock…
      </p>
    )
  }

  return (
    <section className="checkout container">
      <p className="checkout__sandbox" role="note">
        <strong>Sandbox.</strong> {summary.sandbox_notice}
      </p>
      <h1>Review your order</h1>
      <p className="checkout__lead">Prices and stock below were checked just now, not when you added the laptops.</p>

      {summary.blockers.length > 0 && (
        <Alert>
          <p>This order cannot go ahead yet:</p>
          <ul>
            {summary.blockers.map((b) => (
              <li key={b}>{b}</li>
            ))}
          </ul>
        </Alert>
      )}

      {summary.lines.length > 0 && (
        <div className="checkout__scroll">
          <table className="checkout__table">
            <thead>
              <tr>
                <th scope="col">Laptop</th>
                <th scope="col">Qty</th>
                <th scope="col">Price today</th>
                <th scope="col">Since you added it</th>
                <th scope="col">Line total</th>
              </tr>
            </thead>
            <tbody>
              {summary.lines.map((line) => (
                <tr key={line.variant_id}>
                  <td data-label="Laptop">
                    {line.name}
                    <span className="num checkout__sku">{line.sku}</span>
                  </td>
                  <td className="num" data-label="Qty">
                    {line.quantity}
                  </td>
                  <td className="num" data-label="Price today">
                    {line.unit_price === null ? (
                      <span className="checkout__muted">Not checked</span>
                    ) : (
                      rupees(line.unit_price)
                    )}
                  </td>
                  <td className="num" data-label="Since you added it">
                    <Change line={line} />
                  </td>
                  <td className="num" data-label="Line total">
                    {line.line_total === null ? '—' : rupees(line.line_total)}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" colSpan={4}>
                  Total
                </th>
                <td className="num" data-label="Total">
                  {rupees(summary.total)}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      )}

      {summary.notices.length > 0 && (
        <section className="checkout__notices">
          <h2>Worth knowing</h2>
          <ul>
            {summary.notices.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </section>
      )}

      <p className="checkout__back">
        <Link to="/cart">Back to cart</Link>
      </p>
    </section>
  )
}
