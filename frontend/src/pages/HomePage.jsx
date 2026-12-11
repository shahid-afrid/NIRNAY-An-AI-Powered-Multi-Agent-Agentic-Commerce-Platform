import { Link } from 'react-router-dom'
import { useAuth } from '../features/auth/useAuth.js'
import './HomePage.css'

const VERDICTS = [
  { label: 'BUY', tone: 'buy', text: 'This exact configuration fits what you told us, at a fair price.' },
  { label: 'WAIT', tone: 'wait', text: 'Right laptop, wrong moment: the price or timing is off.' },
  { label: 'ALTERNATIVE', tone: 'alt', text: 'Another configuration meets your needs better or for less.' },
  { label: 'AVOID', tone: 'avoid', text: 'It misses a requirement, or the evidence shows a real risk.' },
]

export default function HomePage() {
  const { user } = useAuth()
  return (
    <section className="home container">
      <div className="home__intro">
        <h1 className="home__title">Know if a laptop is right for you before you pay for it.</h1>
        <p className="home__lead">
          Tell NIRNAY how you will use it and what you can spend. It checks every specification
          against its source, scores the exact configuration for your needs and gives you one of
          four verdicts, with the reasons written down.
        </p>
        <Link className="btn btn--primary" to={user ? '/dashboard' : '/register'}>
          {user ? 'Go to your dashboard' : 'Create a free account'}
        </Link>
      </div>
      <ol className="verdict-list" aria-label="The four verdicts">
        {VERDICTS.map((v) => (
          <li key={v.label} className="verdict-list__row">
            <span className={`stamp stamp--${v.tone}`}>{v.label}</span>
            <span>{v.text}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}
