import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import { listOrders } from '../../services/orderService.js'
import { rupees, when } from '../receipts/format.js'
import './Orders.css'

export function OrderStatus({ status }) {
  const confirmed = status === 'confirmed'
  return (
    <span className={`order-status ${confirmed ? 'order-status--ok' : 'order-status--failed'}`}>
      {confirmed ? 'Confirmed' : 'Payment declined'}
    </span>
  )
}

export default function OrdersPage() {
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    listOrders(controller.signal)
      .then(setOrders)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(err.message)
      })
    return () => controller.abort()
  }, [])

  return (
    <section className="orders container">
      <h1>Orders</h1>
      <p className="orders__note">Sandbox orders: no shop received them and no money moved.</p>
      {error && <Alert>{error}</Alert>}
      {!error && !orders && (
        <p className="page-loading" role="status">
          Loading orders…
        </p>
      )}
      {orders && orders.length === 0 && (
        <p className="orders__empty">
          No orders yet. When you pay for a laptop in the <Link to="/cart">sandbox checkout</Link>, it shows up here
          with its warranty and return dates.
        </p>
      )}
      {orders && orders.length > 0 && (
        <ol className="orders__list">
          {orders.map((order) => (
            <li key={order.id}>
              <Link to={`/orders/${order.id}`} className="orders__row">
                <OrderStatus status={order.status} />
                <span className="orders__title">
                  {order.title}
                  {order.item_count > 1 && <span className="orders__count"> · {order.item_count} laptops</span>}
                </span>
                <span className="num orders__total">{rupees(order.total_amount)}</span>
                <time className="orders__date" dateTime={order.created_at}>
                  {when(order.created_at)}
                </time>
              </Link>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
