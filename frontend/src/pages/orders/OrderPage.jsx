import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { askAboutOrder, getOrder, getOwnership } from '../../services/orderService.js'
import { rupees, when } from '../receipts/format.js'
import { OrderStatus } from './OrdersPage.jsx'
import './Orders.css'

const COVER_TEXT = {
  active: 'Active',
  ended: 'Ended',
  unconfirmed: 'Not confirmed',
  conflicting: 'Sources disagree',
  unknown: 'Unknown',
}
const SUGGESTED = ['When does my warranty end?', 'Can I still return it?', 'What did I pay?']

function day(iso) {
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

function Cover({ cover }) {
  return (
    <li className={`cover cover--${cover.status}`}>
      <div className="cover__top">
        <span className="cover__label">{cover.label}</span>
        <span className="cover__status">{COVER_TEXT[cover.status]}</span>
      </div>
      {cover.ends_on && (
        <p className="cover__date">
          {cover.days_left >= 0
            ? `Until ${day(cover.ends_on)} · ${cover.days_left} days left`
            : `Ended ${day(cover.ends_on)}`}
        </p>
      )}
      <p className="cover__note">{cover.note}</p>
      {cover.sources.length > 0 && (
        <p className="cover__sources">
          Source:{' '}
          {cover.sources.map((s, i) => (
            <span key={`${s.name}-${i}`}>
              {i > 0 && ', '}
              {s.url ? (
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.name}
                </a>
              ) : (
                s.name
              )}{' '}
              ({s.status.replaceAll('_', ' ')})
            </span>
          ))}
        </p>
      )}
    </li>
  )
}

function Ask({ orderId }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function ask(text) {
    const asked = text.trim()
    if (asked.length < 3) return
    setQuestion(asked)
    setBusy(true)
    setError('')
    try {
      setAnswer(await askAboutOrder(orderId, asked))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="order__section" aria-labelledby="ask-title">
      <h2 id="ask-title">Ask about this order</h2>
      <div className="order__suggested">
        {SUGGESTED.map((text) => (
          <button key={text} type="button" className="chip" disabled={busy} onClick={() => ask(text)}>
            {text}
          </button>
        ))}
      </div>
      <form
        className="order__ask"
        onSubmit={(event) => {
          event.preventDefault()
          ask(question)
        }}
      >
        <label htmlFor="order-question">Your question</label>
        <div className="order__ask-row">
          <input
            id="order-question"
            value={question}
            minLength={3}
            maxLength={300}
            onChange={(event) => setQuestion(event.target.value)}
          />
          <button type="submit" className="btn btn--primary" disabled={busy || question.trim().length < 3}>
            {busy ? 'Asking…' : 'Ask'}
          </button>
        </div>
      </form>
      {error && <Alert>{error}</Alert>}
      {answer && (
        <div className="order__answer" aria-live="polite">
          <p>{answer.answer}</p>
          <p className="order__answer-source">
            {answer.answer_source === 'gemini'
              ? 'Written by Gemini from this order record, then checked against it.'
              : 'Built from this order record.'}
          </p>
          {answer.warnings.map((warning) => (
            <p key={warning} className="order__answer-source">
              {warning}
            </p>
          ))}
        </div>
      )}
    </section>
  )
}

export default function OrderPage() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    Promise.all([getOrder(id, controller.signal), getOwnership(id, controller.signal)])
      .then(([order, ownership]) => setData({ order, ownership }))
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [id])

  if (error)
    return (
      <section className="order container">
        <Link to="/orders">All orders</Link>
        <Alert>{error}</Alert>
      </section>
    )
  if (!data)
    return (
      <p className="page-loading container" role="status">
        Loading order…
      </p>
    )

  const { order, ownership } = data
  const confirmed = order.status === 'confirmed'
  return (
    <section className="order container">
      <Link to="/orders">All orders</Link>
      <header className="order__head">
        <OrderStatus status={order.status} />
        <h1>{order.items.map((item) => item.variant_name_snapshot).join(', ')}</h1>
        <dl className="order__facts">
          <div>
            <dt>{confirmed ? 'Paid' : 'Attempted'}</dt>
            <dd className="num">{rupees(order.total_amount)}</dd>
          </div>
          <div>
            <dt>Ordered</dt>
            <dd>{when(order.created_at)}</dd>
          </div>
          {order.payment && (
            <div>
              <dt>Sandbox reference</dt>
              <dd className="num">{order.payment.reference}</dd>
            </div>
          )}
        </dl>
      </header>
      {ownership.sandbox_note && (
        <p role="note" className="order__sandbox">
          {ownership.sandbox_note}
        </p>
      )}

      <section className="order__section" aria-labelledby="cover-title">
        <h2 id="cover-title">Warranty and returns</h2>
        {!confirmed && (
          <p className="orders__empty">The payment did not go through, so nothing was ordered and nothing covers it.</p>
        )}
        {ownership.items
          .filter((item) => item.coverage.length > 0)
          .map((item) => (
            <div key={item.variant_id} className="order__cover">
              {ownership.items.length > 1 && <h3>{item.name}</h3>}
              <ul className="cover__list">
                {item.coverage.map((cover) => (
                  <Cover key={cover.kind} cover={cover} />
                ))}
              </ul>
            </div>
          ))}
      </section>

      <section className="order__section" aria-labelledby="paid-title">
        <h2 id="paid-title">What was ordered</h2>
        <ul className="order__items">
          {order.items.map((item) => (
            <li key={item.variant_id}>
              <span>{item.variant_name_snapshot}</span>
              <span className="num">
                {item.quantity} × {rupees(item.unit_price)}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section className="order__section" aria-labelledby="timeline-title">
        <h2 id="timeline-title">Timeline</h2>
        <ol className="timeline">
          {ownership.timeline.map((event) => (
            <li key={`${event.at}-${event.title}`}>
              <time dateTime={event.at}>{when(event.at)}</time>
              <strong>{event.title}</strong>
              {event.detail && <span>{event.detail}</span>}
            </li>
          ))}
        </ol>
      </section>

      {confirmed && <Ask orderId={order.id} />}
    </section>
  )
}
