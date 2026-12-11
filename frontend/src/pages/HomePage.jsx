import './HomePage.css'

const VERDICTS = [
  { label: 'BUY', tone: 'buy', text: 'The product is a good match for your needs.' },
  { label: 'WAIT', tone: 'wait', text: 'The timing or price is not ideal yet.' },
  { label: 'ALTERNATIVE', tone: 'alt', text: 'Another product fits your needs better.' },
  { label: 'AVOID', tone: 'avoid', text: 'Significant risks, or it misses your requirements.' },
]

export default function HomePage() {
  return (
    <section className="hero container">
      <p className="hero__eyebrow">Evidence-first laptop decisions</p>
      <h1 className="hero__title">Make every purchase a wise decision.</h1>
      <p className="hero__lead">
        NIRNAY understands what you need, checks the evidence behind every claim and tells you
        honestly whether to buy, wait, choose something else or walk away.
      </p>
      <ul className="verdicts">
        {VERDICTS.map((v) => (
          <li key={v.label} className={`verdict verdict--${v.tone}`}>
            <strong>{v.label}</strong>
            <span>{v.text}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
