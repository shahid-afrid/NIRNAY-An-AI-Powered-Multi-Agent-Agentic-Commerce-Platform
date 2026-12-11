import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <section className="container page-loading">
      <h1>This page does not exist</h1>
      <p>
        <Link to="/">Back to NIRNAY</Link>
      </p>
    </section>
  )
}
