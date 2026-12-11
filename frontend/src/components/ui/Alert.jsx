import './ui.css'

export default function Alert({ tone = 'error', children }) {
  if (!children) return null
  return (
    <div className={`alert alert--${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  )
}
