import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import VerdictStamp from '../../components/VerdictStamp.jsx'
import Alert from '../../components/ui/Alert.jsx'
import { getReceipt } from '../../services/receiptService.js'
import { CHECK_TEXT, label, rupees, when } from './format.js'
import './Receipts.css'

function List({ items, empty }) {
  if (!items.length) return <p className="receipt__none">{empty}</p>
  return (
    <ul className="receipt__list">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  )
}

export default function ReceiptPage() {
  const { id } = useParams()
  const [receipt, setReceipt] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getReceipt(id, controller.signal)
      .then(setReceipt)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [id])

  if (error) {
    return (
      <section className="receipt container">
        <Alert>{error}</Alert>
        <Link to="/receipts">Back to receipts</Link>
      </section>
    )
  }
  if (!receipt) {
    return (
      <p className="container page-loading" role="status">
        Loading receipt…
      </p>
    )
  }

  const c = receipt.content
  const v = c.verdict
  return (
    <article className="receipt container">
      <div className="receipt__top">
        <p className="receipt__meta">
          Receipt saved {when(receipt.created_at)} · rules {c.rules_version}
        </p>
        <button type="button" className="btn btn--secondary receipt__print" onClick={() => window.print()}>
          Print or save as PDF
        </button>
      </div>
      <header className="receipt__head">
        <VerdictStamp verdict={v.verdict} />
        <h1>{c.explanation.headline}</h1>
        <p className="receipt__product">
          {c.product.name} <span className="num">{c.product.sku}</span>
        </p>
        <dl className="receipt__facts">
          <div>
            <dt>Score</dt>
            <dd className="num">{v.score}/100</dd>
          </div>
          <div>
            <dt>Confidence</dt>
            <dd>{v.confidence}</dd>
          </div>
          <div>
            <dt>Price on record</dt>
            <dd className="num">{rupees(c.price.listed_price)}</dd>
          </div>
          <div>
            <dt>Price evidence</dt>
            <dd>{c.price.price_evidence}</dd>
          </div>
        </dl>
      </header>

      {receipt.changes_since.length > 0 && (
        <Alert>
          Since this receipt was saved: {receipt.changes_since.join(' ')} The verdict below may no longer hold.
        </Alert>
      )}

      <section className="receipt__section">
        <h2>Why</h2>
        <p>{c.explanation.why}</p>
        <p className="receipt__source">
          {c.explanation_source === 'gemini'
            ? 'Written by Gemini from the computed result.'
            : 'Written from the computed result by fixed rules.'}
        </p>
        <h3>What decided it</h3>
        <ul className="receipt__list">
          {v.reasons.map((r) => (
            <li key={r.rule + r.detail}>{r.detail}</li>
          ))}
        </ul>
        {v.alternative_sku && (
          <p>
            Better match among the laptops compared: <span className="num">{v.alternative_sku}</span>
          </p>
        )}
      </section>

      <section className="receipt__section">
        <h2>Your requirements</h2>
        <div className="receipt__scroll">
          <table className="receipt__table">
            <thead>
              <tr>
                <th scope="col">Need</th>
                <th scope="col">Target</th>
                <th scope="col">This laptop</th>
                <th scope="col">Result</th>
              </tr>
            </thead>
            <tbody>
              {c.requirement_checks.map((check) => (
                <tr key={check.key}>
                  <td>{check.label}</td>
                  <td className="num">{check.target}</td>
                  <td className="num">{check.actual}</td>
                  <td className={`receipt__check receipt__check--${check.status}`}>{CHECK_TEXT[check.status]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="receipt__section">
        <h2>Score breakdown</h2>
        <div className="receipt__scroll">
          <table className="receipt__table">
            <tbody>
              {c.score_components.map((part) => (
                <tr key={part.key}>
                  <td>{part.label}</td>
                  <td className="num receipt__points">
                    {part.points} of {part.weight}
                  </td>
                  <td>{[...part.reasons, ...part.missing.map((m) => `Missing: ${m}`)].join('; ')}</td>
                </tr>
              ))}
              {c.limitations.map((item) => (
                <tr key={item.reason}>
                  <td>Limitation</td>
                  <td className="num receipt__points">−{item.points}</td>
                  <td>{item.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="receipt__columns">
        <section className="receipt__section">
          <h2>Advantages</h2>
          <List items={c.advantages} empty="None recorded." />
        </section>
        <section className="receipt__section">
          <h2>Disadvantages</h2>
          <List items={c.disadvantages} empty="None recorded." />
        </section>
        <section className="receipt__section">
          <h2>Risks</h2>
          <List items={c.risks} empty="None recorded." />
        </section>
        <section className="receipt__section">
          <h2>Missing information</h2>
          <List items={c.missing_information} empty="Nothing missing." />
        </section>
      </div>

      <section className="receipt__section">
        <h2>Specifications on record</h2>
        <dl className="receipt__specs">
          {c.specifications.map((spec) => (
            <div key={spec.key}>
              <dt>{spec.label}</dt>
              <dd className="num">{spec.value ?? 'unknown'}</dd>
            </div>
          ))}
        </dl>
      </section>

      {c.alternatives.length > 0 && (
        <section className="receipt__section">
          <h2>Also compared</h2>
          <ul className="receipt__list">
            {c.alternatives.map((alt) => (
              <li key={alt.variant_id}>
                {alt.name} <span className="num">{alt.score}/100</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="receipt__section">
        <h2>Evidence sources</h2>
        {c.evidence_sources.length === 0 ? (
          <p className="receipt__none">No sources were on record for this laptop.</p>
        ) : (
          <div className="receipt__scroll">
            <table className="receipt__table receipt__table--wide">
              <thead>
                <tr>
                  <th scope="col">Claim</th>
                  <th scope="col">Value</th>
                  <th scope="col">Source</th>
                  <th scope="col">Checked</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {c.evidence_sources.map((s) => (
                  <tr key={s.claim + s.value + s.source_name}>
                    <td>{s.label}</td>
                    <td className="num">{s.value}</td>
                    <td>
                      {s.source_url ? (
                        <a href={s.source_url} target="_blank" rel="noreferrer">
                          {s.source_name}
                        </a>
                      ) : (
                        s.source_name
                      )}
                    </td>
                    <td className="num">{new Date(s.retrieved_at).toLocaleDateString('en-IN')}</td>
                    <td>{label(s.status)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <Link to="/receipts">All receipts</Link>
    </article>
  )
}
