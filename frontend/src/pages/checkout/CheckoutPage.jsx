import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { approveCheckout, getCheckoutSummary, newAttemptKey, placeOrder } from '../../services/checkoutService.js'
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

function time(iso) {
  return new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })
}

function Approval({ summary, onApproved, onChanged }) {
  const [acknowledged, setAcknowledged] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const needsAck = summary.requires_acknowledgement

  async function approve() {
    setBusy(true)
    setError('')
    try {
      onApproved(await approveCheckout(summary.fingerprint, acknowledged))
    } catch (err) {
      setError(err.message)
      if (err.details?.code === 'summary_changed') onChanged()
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="checkout__approve" aria-labelledby="approve-title">
      <h2 id="approve-title">Approve this order</h2>
      <p>
        Nothing happens until you approve. Your approval covers exactly the order above, for 15 minutes, and does not
        take a payment.
      </p>
      {needsAck && (
        <label className="checkout__ack">
          <input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} />I
          have seen the price changes since I added these laptops.
        </label>
      )}
      {error && <Alert>{error}</Alert>}
      <button
        type="button"
        className="btn btn--primary"
        disabled={busy || (needsAck && !acknowledged)}
        onClick={approve}
      >
        {busy ? 'Approving…' : `Approve sandbox order of ${rupees(summary.total)}`}
      </button>
    </section>
  )
}

function Payment({ approval, onPlaced, onRestart }) {
  const [decline, setDecline] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [declined, setDeclined] = useState(null)
  const attemptKey = useRef(null)

  async function pay() {
    setBusy(true)
    setError('')
    setDeclined(null)
    attemptKey.current ??= newAttemptKey()
    try {
      const order = await placeOrder(approval.approval_id, decline ? 'decline' : 'success', attemptKey.current)
      attemptKey.current = null
      if (order.status === 'confirmed') onPlaced(order)
      else setDeclined(order)
    } catch (err) {
      // Keep the key when the server never answered: the retry then returns that request's order, if it got through.
      if (err.status) attemptKey.current = null
      setError(err.message)
      if (['approval_expired', 'summary_changed', 'approval_used'].includes(err.details?.code)) onRestart()
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="checkout__approve" aria-labelledby="pay-title">
      <h2 id="pay-title">Pay in the sandbox</h2>
      <p role="status">
        Approved: {rupees(approval.total)}, valid until {time(approval.expires_at)}. Nothing has been paid yet.
      </p>
      {declined && <Alert>{declined.payment?.failure_reason} Your cart is unchanged and you can try again.</Alert>}
      {error && <Alert>{error}</Alert>}
      <details className="checkout__options">
        <summary>Sandbox options</summary>
        <label className="checkout__ack">
          <input type="checkbox" checked={decline} onChange={(event) => setDecline(event.target.checked)} />
          Simulate a declined payment, to see how NIRNAY handles it.
        </label>
      </details>
      <button type="button" className="btn btn--primary" disabled={busy} onClick={pay}>
        {busy ? 'Paying…' : `Pay ${rupees(approval.total)} in sandbox`}
      </button>
    </section>
  )
}

export default function CheckoutPage() {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [approval, setApproval] = useState(null)
  const [order, setOrder] = useState(null)

  function reload() {
    getCheckoutSummary()
      .then(setSummary)
      .catch((err) => setError(err.message))
  }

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
        Checking prices and stock…
      </p>
    )
  }

  return (
    <section className="checkout container">
      <p className="checkout__sandbox" role="note">
        <strong>Sandbox.</strong> {summary.sandbox_notice}
      </p>
      <h1>Review your order</h1>
      <p className="checkout__lead">
        Prices and stock below were read from NIRNAY&apos;s records just now, not when you added the laptops. A price on
        record is not always today&apos;s shop price.
      </p>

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
                <th scope="col">Price on record</th>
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
                  <td className="num" data-label="Price on record">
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

      {order && (
        <section className="checkout__approved" role="status">
          <h2>Sandbox order confirmed</h2>
          <p>
            Reference <span className="num">{order.payment.reference}</span>. {order.sandbox_notice}
          </p>
          <Link to="/dashboard">Go to your dashboard</Link>
        </section>
      )}
      {approval && !order && (
        <Payment
          approval={approval}
          onPlaced={setOrder}
          onRestart={() => {
            setApproval(null)
            reload()
          }}
        />
      )}
      {!approval && !order && summary.lines.length > 0 && summary.blockers.length === 0 && (
        <Approval summary={summary} onApproved={setApproval} onChanged={reload} />
      )}

      <p className="checkout__back">
        <Link to="/cart">Back to cart</Link>
      </p>
    </section>
  )
}
