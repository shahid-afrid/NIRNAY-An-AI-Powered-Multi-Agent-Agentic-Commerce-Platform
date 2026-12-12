import { useState } from 'react'
import { Link } from 'react-router-dom'
import VerdictStamp from '../../components/VerdictStamp.jsx'
import Alert from '../../components/ui/Alert.jsx'
import Button from '../../components/ui/Button.jsx'
import { assistantService } from '../../services/assistantService.js'
import { addToCart } from '../../services/cartService.js'
import { label, rupees, specLabel } from '../receipts/format.js'

const MAX_CHOSEN = 4
const PRICE_FIT = {
  within_budget: 'within your budget',
  over_budget_stretch: 'a little over your budget',
  price_unknown: 'price not checked',
  no_budget: 'no budget given',
}
// Keys match exclusion_reason() in the backend research service.
const EXCLUDED = {
  over_budget: 'over budget',
  out_of_stock: 'out of stock',
  no_dedicated_gpu: 'no graphics card',
  operating_system: 'other operating system',
  avoided_brand: 'a brand you avoid',
  not_preferred_brand: 'not a brand you prefer',
  too_little_ram: 'too little memory',
}

function excludedText(excluded) {
  const parts = Object.entries(excluded)
    .filter(([, count]) => count > 0)
    .map(([reason, count]) => `${count} ${EXCLUDED[reason] ?? label(reason)}`)
  return parts.length ? `Left out: ${parts.join(', ')}.` : ''
}

// Same form as the cart and receipts: brand, family and model, then the exact configuration.
function fullName(v) {
  return `${v.brand} ${v.family} ${v.model} (${v.variant_name})`
}

function specs(v) {
  return [
    v.ram_gb && `${v.ram_gb} GB memory`,
    v.storage_gb && `${v.storage_gb} GB storage`,
    v.gpu,
    v.weight_kg && `${Number(v.weight_kg)} kg`,
  ]
    .filter(Boolean)
    .join(' · ')
}

function Verdict({ decision, name }) {
  const [adding, setAdding] = useState(false)
  const [added, setAdded] = useState(false)
  const [error, setError] = useState('')
  const { verdict, explanation } = decision

  async function add() {
    setAdding(true)
    setError('')
    try {
      await addToCart(verdict.selected_variant_id, decision.receipt_id)
      setAdded(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setAdding(false)
    }
  }

  return (
    <section className="verdict" aria-labelledby="verdict-title">
      <div className="verdict__top">
        <VerdictStamp verdict={verdict.verdict} />
        <span className="verdict__score num">
          {Number(verdict.score).toFixed(0)}/100 · {verdict.confidence} confidence
        </span>
      </div>
      <h2 id="verdict-title">{explanation.headline}</h2>
      <p className="verdict__name">{name}</p>
      <p>{explanation.why}</p>
      {explanation.compromises.length > 0 && (
        <ul className="verdict__list">
          {explanation.compromises.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
      )}
      <p className="verdict__source">
        {decision.explanation_source === 'gemini'
          ? 'Verdict and score from NIRNAY’s rules; Gemini wrote the explanation from them.'
          : 'Verdict, score and explanation from NIRNAY’s rules.'}
      </p>
      {decision.warnings.map((w) => (
        <p key={w} className="verdict__source">
          {w}
        </p>
      ))}
      <Alert>{error}</Alert>
      <div className="verdict__actions">
        <Link className="btn btn--secondary" to={`/receipts/${decision.receipt_id}`}>
          Open the decision receipt
        </Link>
        {added ? (
          <Link className="btn btn--primary" to="/cart">
            Added. Review your cart
          </Link>
        ) : (
          <Button loading={adding} onClick={add}>
            {verdict.verdict === 'BUY' ? 'Add to cart' : 'Add to cart anyway'}
          </Button>
        )}
      </div>
      {!added && verdict.verdict !== 'BUY' && (
        <p className="verdict__source">
          NIRNAY did not say BUY. Adding it is your call; nothing is ordered until you approve the checkout.
        </p>
      )}
    </section>
  )
}

export default function Shortlist({ sessionId }) {
  const [research, setResearch] = useState(null)
  const [chosen, setChosen] = useState([])
  const [decision, setDecision] = useState(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  async function find() {
    setBusy('research')
    setError('')
    setDecision(null)
    try {
      const data = await assistantService.research(sessionId)
      setResearch(data)
      setChosen([])
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  async function decide() {
    setBusy('decide')
    setError('')
    try {
      setDecision(await assistantService.decide(sessionId, chosen))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy('')
    }
  }

  function toggle(id) {
    setDecision(null)
    setChosen((current) => (current.includes(id) ? current.filter((c) => c !== id) : [...current, id]))
  }

  const candidates = research?.research.candidates ?? []
  const nameOf = (id) => {
    const v = candidates.find((c) => c.variant.id === id)?.variant
    return v ? fullName(v) : ''
  }

  return (
    <section className="shortlist" aria-labelledby="shortlist-title">
      <div className="shortlist__head">
        <div>
          <h2 id="shortlist-title">Laptops that fit</h2>
          <p className="shortlist__meta">
            {research
              ? `${candidates.length} of ${research.research.catalogue_size} laptops in the catalogue fit. ${excludedText(research.research.excluded)}`
              : 'NIRNAY checks every laptop in its catalogue against your requirements and shows where each fact comes from.'}
          </p>
        </div>
        <Button variant={research ? 'secondary' : 'primary'} loading={busy === 'research'} onClick={find}>
          {research ? 'Search again' : 'Find laptops'}
        </Button>
      </div>
      <Alert>{error}</Alert>

      {research?.summary && (
        <div className="shortlist__summary">
          <p>{research.summary}</p>
          <p className="verdict__source">Written by Gemini from the evidence below.</p>
        </div>
      )}
      {research?.research.notes.map((note) => (
        <p key={note} className="shortlist__note">
          {note}
        </p>
      ))}

      {research && candidates.length === 0 && (
        <p className="shortlist__note">
          Nothing in the catalogue fits all of your requirements. Try a higher budget or mark something as not needed.
        </p>
      )}

      {candidates.length > 0 && (
        <>
          <ol className="candidates">
            {candidates.map(({ variant, price_fit, missing, conflicts }) => {
              const picked = chosen.includes(variant.id)
              const order = chosen.indexOf(variant.id) + 1
              return (
                <li key={variant.id} className={`candidate${picked ? ' candidate--picked' : ''}`}>
                  <label className="candidate__pick">
                    <input
                      type="checkbox"
                      checked={picked}
                      disabled={!picked && chosen.length >= MAX_CHOSEN}
                      onChange={() => toggle(variant.id)}
                    />
                    <span className="candidate__name">{fullName(variant)}</span>
                    {picked && (
                      <span className="candidate__order">{order === 1 ? 'Verdict on this' : `#${order}`}</span>
                    )}
                  </label>
                  <p className="candidate__price">
                    {variant.listed_price == null ? (
                      'Price not checked'
                    ) : (
                      <>
                        <span className="num">{rupees(variant.listed_price)}</span> · {PRICE_FIT[price_fit]}
                      </>
                    )}
                  </p>
                  <p className="candidate__specs">{specs(variant)}</p>
                  {missing.length > 0 && (
                    <p className="candidate__warn">No source yet for: {missing.map(specLabel).join(', ')}</p>
                  )}
                  {conflicts.length > 0 && (
                    <p className="candidate__warn">Sources disagree on: {conflicts.map(specLabel).join(', ')}</p>
                  )}
                </li>
              )
            })}
          </ol>
          <div className="shortlist__actions">
            <Button loading={busy === 'decide'} disabled={chosen.length === 0} onClick={decide}>
              {chosen.length > 1 ? `Compare ${chosen.length} and give a verdict` : 'Give a verdict'}
            </Button>
            <p className="shortlist__meta">
              Pick up to {MAX_CHOSEN}. The verdict is about the first one you pick; the others are what it is compared
              with.
            </p>
          </div>
        </>
      )}

      {decision && <Verdict decision={decision} name={nameOf(decision.verdict.selected_variant_id)} />}
    </section>
  )
}
