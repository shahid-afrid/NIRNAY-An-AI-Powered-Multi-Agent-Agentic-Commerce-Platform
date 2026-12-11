import { useCallback, useEffect, useState } from 'react'
import { fetchHealth } from '../services/healthService.js'
import './ServiceStatus.css'

const CHECKING = { status: 'loading', message: 'Checking connection…' }

export default function ServiceStatus() {
  const [state, setState] = useState(CHECKING)

  const runCheck = useCallback((signal) => {
    return fetchHealth(signal)
      .then((data) => setState({ status: 'ok', message: `Connected to ${data.service} API` }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState({ status: 'error', message: error.message })
      })
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    runCheck(controller.signal)
    return () => controller.abort()
  }, [runCheck])

  function retry() {
    setState(CHECKING)
    runCheck()
  }

  return (
    <div className={`service-status service-status--${state.status}`} role="status">
      <span className="service-status__dot" aria-hidden="true" />
      <span>{state.message}</span>
      {state.status === 'error' && (
        <button type="button" className="service-status__retry" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  )
}
