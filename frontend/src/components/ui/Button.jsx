import './ui.css'

export default function Button({ variant = 'primary', loading = false, children, disabled, ...props }) {
  return (
    <button className={`btn btn--${variant}`} disabled={disabled || loading} aria-busy={loading} {...props}>
      {loading ? 'Please wait…' : children}
    </button>
  )
}
