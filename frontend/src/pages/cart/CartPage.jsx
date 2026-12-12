import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { checkPrice, getCart, removeItem, setQuantity } from '../../services/cartService.js'
import { rupees } from '../receipts/format.js'
import './CartPage.css'

const QUANTITIES = [1, 2, 3]
const AVAILABILITY = {
  in_stock: 'In stock',
  limited: 'Limited stock',
  out_of_stock: 'Out of stock',
  unknown: 'Stock not confirmed',
}

function PriceChange({ line }) {
  if (!line.price_changed || line.price_at_add === null || line.current_price === null) return null
  const diff = Number(line.current_price) - Number(line.price_at_add)
  const word = diff > 0 ? 'more' : 'less'
  return (
    <p className={`cart-line__change cart-line__change--${diff > 0 ? 'up' : 'down'}`}>
      {rupees(Math.abs(diff))} {word} than when you added it ({rupees(line.price_at_add)}).
    </p>
  )
}

function CartLine({ line, busy, onQuantity, onRemove }) {
  const [insight, setInsight] = useState(null)
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')

  async function runPriceCheck() {
    setChecking(true)
    setError('')
    try {
      setInsight(await checkPrice(line.item_id))
    } catch (err) {
      setError(err.message)
    } finally {
      setChecking(false)
    }
  }

  return (
    <li className="cart-line">
      <div className="cart-line__main">
        <h2 className="cart-line__name">{line.name}</h2>
        <p className="cart-line__meta">
          <span className="num">{line.sku}</span> · {AVAILABILITY[line.availability] ?? line.availability}
          {line.receipt_id && (
            <>
              {' '}
              · <Link to={`/receipts/${line.receipt_id}`}>Why this laptop</Link>
            </>
          )}
        </p>
        <PriceChange line={line} />
        {insight && <p className={`cart-line__insight cart-line__insight--${insight.status}`}>{insight.note}</p>}
        {error && <p className="cart-line__error">{error}</p>}
        <div className="cart-line__actions">
          <label>
            Quantity{' '}
            <select
              value={line.quantity}
              disabled={busy}
              onChange={(event) => onQuantity(line.item_id, Number(event.target.value))}
            >
              {QUANTITIES.map((q) => (
                <option key={q} value={q}>
                  {q}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn btn--ghost" disabled={checking} onClick={runPriceCheck}>
            {checking ? 'Checking…' : 'Is this a good price?'}
          </button>
          <button type="button" className="btn btn--ghost" disabled={busy} onClick={() => onRemove(line.item_id)}>
            Remove
          </button>
        </div>
      </div>
      {line.current_price === null ? (
        <p className="cart-line__price cart-line__price--unknown">Price not checked</p>
      ) : (
        <p className="num cart-line__price">{rupees(line.current_price)}</p>
      )}
    </li>
  )
}

export default function CartPage() {
  const [cart, setCart] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    getCart(controller.signal)
      .then(setCart)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  async function update(action) {
    setBusy(true)
    setError('')
    try {
      setCart(await action())
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!cart && !error) {
    return (
      <p className="container page-loading" role="status">
        Loading your cart…
      </p>
    )
  }

  return (
    <section className="cart container">
      <h1>Your cart</h1>
      {error && <Alert>{error}</Alert>}
      {cart && cart.items.length === 0 && (
        <p className="cart__empty">
          Your cart is empty. <Link to="/assistant">Find a laptop</Link> and add it once NIRNAY has given you a verdict.
        </p>
      )}
      {cart && cart.items.length > 0 && (
        <>
          <ul className="cart__lines">
            {cart.items.map((line) => (
              <CartLine
                key={line.item_id}
                line={line}
                busy={busy}
                onQuantity={(id, quantity) => update(() => setQuantity(id, quantity))}
                onRemove={(id) => update(() => removeItem(id))}
              />
            ))}
          </ul>
          <div className="cart__total">
            <span>Total of checked prices</span>
            <span className="num">{rupees(cart.known_total)}</span>
          </div>
          <p className="cart__next">
            <Link className="btn btn--primary" to="/checkout">
              Review order
            </Link>
          </p>
          {cart.unknown_prices > 0 && (
            <Alert>
              {cart.unknown_prices === 1 ? 'One price has' : `${cart.unknown_prices} prices have`} not been checked.
              Checkout needs a checked price for every laptop.
            </Alert>
          )}
        </>
      )}
    </section>
  )
}
