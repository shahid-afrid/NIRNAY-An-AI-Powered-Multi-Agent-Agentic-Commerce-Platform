import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './useAuth.js'

export default function RequireAuth({ children }) {
  const { status } = useAuth()
  const location = useLocation()
  if (status === 'checking') {
    return (
      <p className="container page-loading" role="status">
        Checking your session…
      </p>
    )
  }
  if (status !== 'signed-in') {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return children
}
