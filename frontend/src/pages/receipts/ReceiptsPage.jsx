import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import VerdictStamp from '../../components/VerdictStamp.jsx'
import Alert from '../../components/ui/Alert.jsx'
import { listReceipts } from '../../services/receiptService.js'
import { when } from './format.js'
import './Receipts.css'

export default function ReceiptsPage() {
  const [receipts, setReceipts] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    listReceipts(controller.signal)
      .then(setReceipts)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  return (
    <section className="receipts container">
      <h1>Decision receipts</h1>
      {error && <Alert>{error}</Alert>}
      {!error && !receipts && (
        <p className="page-loading" role="status">
          Loading receipts…
        </p>
      )}
      {receipts && receipts.length === 0 && (
        <p className="receipts__empty">
          No receipts yet. <Link to="/assistant">Find a laptop</Link> and each verdict you get is saved here.
        </p>
      )}
      {receipts && receipts.length > 0 && (
        <ol className="receipts__list">
          {receipts.map((r) => (
            <li key={r.id}>
              <Link to={`/receipts/${r.id}`} className="receipts__row">
                <VerdictStamp verdict={r.verdict} />
                <span className="receipts__name">{r.product_name}</span>
                <span className="num receipts__score">{r.score}/100</span>
                <time className="receipts__date" dateTime={r.created_at}>
                  {when(r.created_at)}
                </time>
              </Link>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
