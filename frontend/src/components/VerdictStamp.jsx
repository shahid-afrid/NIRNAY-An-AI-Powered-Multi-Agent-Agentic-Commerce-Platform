const CLASS = { BUY: 'buy', WAIT: 'wait', ALTERNATIVE: 'alt', AVOID: 'avoid' }

export default function VerdictStamp({ verdict }) {
  return <span className={`stamp stamp--${CLASS[verdict] ?? 'wait'}`}>{verdict}</span>
}
