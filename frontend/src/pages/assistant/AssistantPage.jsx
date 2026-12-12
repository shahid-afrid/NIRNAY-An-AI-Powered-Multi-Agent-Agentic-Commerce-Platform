import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import Alert from '../../components/ui/Alert.jsx'
import Button from '../../components/ui/Button.jsx'
import { ESSENTIAL_LABELS } from '../../features/requirements/options.js'
import RequirementsForm from '../../features/requirements/RequirementsForm.jsx'
import { assistantService } from '../../services/assistantService.js'
import './AssistantPage.css'
import Shortlist from './Shortlist.jsx'

const EXAMPLE = 'I am a CSE student. I need a laptop under ₹70,000 for coding, machine learning basics and college work.'
const EMPTY = {
  customer_type: null,
  budget_max_inr: null,
  budget_flexible: null,
  primary_use: null,
  secondary_uses: [],
  ml_workload: null,
  min_ram_gb: null,
  needs_dedicated_gpu: null,
  portability_importance: null,
  battery_importance: null,
  preferred_brands: [],
  avoided_brands: [],
  operating_system: null,
}

export default function AssistantPage() {
  const [params, setParams] = useSearchParams()
  const sessionId = params.get('session')
  const [message, setMessage] = useState('')
  const [turns, setTurns] = useState([])
  const [result, setResult] = useState(null)
  const [version, setVersion] = useState(0)
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [saving, setSaving] = useState(false)
  const [useForm, setUseForm] = useState(false)
  const [aiDown, setAiDown] = useState(false)

  useEffect(() => {
    if (!sessionId || result) return undefined
    let active = true
    assistantService
      .getSession(sessionId)
      .then((data) => active && setResult(data))
      .catch((err) => active && setError(err.message))
    return () => {
      active = false
    }
  }, [sessionId, result])

  function accept(data) {
    setResult(data)
    setVersion((v) => v + 1)
    if (data.session_id !== sessionId) setParams({ session: data.session_id }, { replace: true })
  }

  async function handleSend(event) {
    event.preventDefault()
    const text = message.trim()
    if (!text) return
    setError('')
    setSending(true)
    try {
      const data = await assistantService.sendMessage(text, sessionId)
      setTurns((t) => [...t, text])
      setMessage('')
      accept(data)
    } catch (err) {
      setError(err.message)
      if (err.details?.code === 'ai_unavailable' && !sessionId) {
        setAiDown(true)
        setUseForm(true)
      }
    } finally {
      setSending(false)
    }
  }

  async function handleStart(requirements) {
    setError('')
    setSaving(true)
    try {
      accept(await assistantService.startFromForm(requirements))
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleSave(requirements) {
    setError('')
    setSaving(true)
    try {
      accept(await assistantService.saveRequirements(sessionId, requirements))
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const questions = result?.follow_up_questions ?? []

  return (
    <section className="assistant container">
      <div className="assistant__conversation">
        <h1>What do you need the laptop for?</h1>
        <p className="assistant__lead">
          Write it the way you would tell a friend: your budget, what you will do on it and anything you care about.
          NIRNAY only records what you say; anything else stays “not stated”.
        </p>

        {turns.length > 0 && (
          <ol className="assistant__turns" aria-label="Your messages">
            {turns.map((turn, i) => (
              <li key={i}>{turn}</li>
            ))}
          </ol>
        )}

        {questions.length > 0 && (
          <div className="assistant__questions" role="status">
            <p>NIRNAY needs to know:</p>
            <ul>
              {questions.map((q) => (
                <li key={q}>{q}</li>
              ))}
            </ul>
          </div>
        )}

        <Alert>{error}</Alert>
        {aiDown && (
          <Alert tone="info">
            Reading free text needs Gemini, which is not available right now. Fill in the form instead: finding
            laptops, verdicts and checkout work without it.
          </Alert>
        )}

        <form onSubmit={handleSend} className="assistant__form">
          <label htmlFor="assistant-message" className="assistant__label">
            {result ? 'Add or answer' : 'Your needs'}
          </label>
          <textarea
            id="assistant-message"
            className="assistant__input"
            rows={4}
            maxLength={2000}
            placeholder={result ? 'For example: my limit is 65k' : EXAMPLE}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <Button type="submit" loading={sending} disabled={message.trim().length < 3}>
            {result ? 'Send' : 'Read my needs'}
          </Button>
        </form>
      </div>

      <aside className="assistant__result" aria-live="polite">
        {result ? (
          <>
            <p className={`assistant__state${result.is_complete ? ' assistant__state--ready' : ''}`}>
              {result.is_complete
                ? 'Requirements complete'
                : `Still needed: ${result.missing_essentials.map((k) => ESSENTIAL_LABELS[k] || k).join(', ')}`}
            </p>
            {result.discarded?.includes('budget_max_inr') && (
              <Alert tone="info">A budget was guessed but you did not write one, so it was left out.</Alert>
            )}
            <RequirementsForm
              key={version}
              initial={result.requirements}
              source={result.source}
              saving={saving}
              onSave={handleSave}
            />
          </>
        ) : useForm ? (
          <RequirementsForm
            initial={EMPTY}
            source="customer_form"
            saving={saving}
            onSave={handleStart}
            submitLabel="Use these requirements"
          />
        ) : (
          <div className="assistant__placeholder">
            <p>Your requirements will appear here for you to check and correct.</p>
            <Button variant="secondary" onClick={() => setUseForm(true)}>
              Fill in a form instead
            </Button>
          </div>
        )}
      </aside>

      {result?.is_complete && <Shortlist key={version} sessionId={result.session_id} />}
    </section>
  )
}
