import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AssistantPage from './AssistantPage.jsx'

const BASE = {
  customer_type: null, budget_max_inr: null, budget_flexible: null, primary_use: null, secondary_uses: [],
  ml_workload: null, min_ram_gb: null, needs_dedicated_gpu: null, portability_importance: null,
  battery_importance: null, preferred_brands: [], avoided_brands: [], operating_system: null, follow_up_questions: [],
}

function reply(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) })
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/assistant']}>
      <Routes>
        <Route path="/assistant" element={<AssistantPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

afterEach(() => vi.restoreAllMocks())

describe('requirement collection', () => {
  it('shows extracted requirements, follow-up questions and unknowns', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      reply({
        session_id: 's1', source: 'intent_agent', is_complete: false, discarded: [],
        missing_essentials: ['budget_max_inr'],
        follow_up_questions: ['What is the most you want to spend, in rupees?'],
        requirements: { ...BASE, primary_use: 'programming', customer_type: 'cs_student' },
      }),
    )
    renderPage()
    await userEvent.type(screen.getByLabelText('Your needs'), 'laptop for coding')
    await userEvent.click(screen.getByRole('button', { name: 'Read my needs' }))

    expect(await screen.findByText('Still needed: Budget')).toBeInTheDocument()
    expect(screen.getByText('What is the most you want to spend, in rupees?')).toBeInTheDocument()
    expect(screen.getByLabelText('Main use')).toHaveValue('programming')
    expect(screen.getByLabelText('Dedicated graphics card')).toHaveValue('')
    expect(within(screen.getByLabelText('Dedicated graphics card')).getByText('Not stated')).toBeInTheDocument()
  })

  it('saves a customer correction', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
    fetchMock.mockImplementationOnce(() =>
      reply({
        session_id: 's1', source: 'intent_agent', is_complete: true, discarded: [], missing_essentials: [],
        follow_up_questions: [], requirements: { ...BASE, primary_use: 'programming', budget_max_inr: 70000 },
      }),
    )
    fetchMock.mockImplementationOnce((url, options) => {
      const sent = JSON.parse(options.body).requirements
      return reply({
        session_id: 's1', source: 'customer_edit', is_complete: true, missing_essentials: [],
        follow_up_questions: [], requirements: sent,
      })
    })
    renderPage()
    await userEvent.type(screen.getByLabelText('Your needs'), 'coding laptop under 70k')
    await userEvent.click(screen.getByRole('button', { name: 'Read my needs' }))

    const save = await screen.findByRole('button', { name: 'Save corrections' })
    expect(save).toBeDisabled()
    const budget = screen.getByLabelText('Budget (₹, maximum)')
    await userEvent.clear(budget)
    await userEvent.type(budget, '60000')
    await userEvent.click(save)

    expect(await screen.findByText('Last changed by you')).toBeInTheDocument()
    const [url, options] = fetchMock.mock.calls[1]
    expect(url).toContain('/assistant/sessions/s1/requirements')
    expect(JSON.parse(options.body).requirements.budget_max_inr).toBe(60000)
  })

  it('explains when the AI is unavailable', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      reply({ error: { code: 'ai_unavailable', message: 'The AI assistant is not configured on this server (GEMINI_API_KEY is missing).' } }, 503),
    )
    renderPage()
    await userEvent.type(screen.getByLabelText('Your needs'), 'laptop for coding')
    await userEvent.click(screen.getByRole('button', { name: 'Read my needs' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('GEMINI_API_KEY is missing')
    expect(screen.getByText(/Fill in the form instead/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Use these requirements' })).toBeDisabled()
  })
})
