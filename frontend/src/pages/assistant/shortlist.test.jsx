import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import Shortlist from './Shortlist.jsx'

function variant(id, model, name, price) {
  return {
    id,
    brand: 'Lenovo',
    family: 'IdeaPad',
    model,
    variant_name: name,
    listed_price: price,
    ram_gb: 16,
    storage_gb: 512,
    gpu: null,
    weight_kg: '1.46',
  }
}

const RESEARCH = {
  session_id: 's1',
  research: {
    candidates: [
      {
        variant: variant('v1', 'Slim 5', '16GB, 512GB SSD', '67490.00'),
        price_fit: 'within_budget',
        claims: [],
        missing: ['battery_wh'],
        conflicts: [],
        outdated: [],
      },
      {
        variant: variant('v2', 'Slim 3', '8GB, 512GB SSD', null),
        price_fit: 'price_unknown',
        claims: [],
        missing: [],
        conflicts: ['ram_gb'],
        outdated: [],
      },
    ],
    excluded: { over_budget: 3 },
    catalogue_size: 12,
    notes: [],
  },
  summary: null,
  gaps: [],
  summary_status: 'skipped',
  warnings: [],
}
const DECISION = {
  session_id: 's1',
  receipt_id: 'r1',
  verdict: {
    verdict: 'WAIT',
    selected_variant_id: 'v1',
    selected_sku: 'A',
    score: '58.5',
    confidence: 'medium',
    reasons: [],
    missing_evidence: [],
  },
  explanation: {
    headline: 'This laptop could fit. Check the open points first.',
    why: 'Battery has no source yet.',
    compromises: [],
    missing_information: [],
  },
  explanation_source: 'template',
  warnings: [],
  comparison: {},
}

beforeEach(() => localStorage.setItem('nirnay.accessToken', 'tok'))
afterEach(() => vi.restoreAllMocks())

describe('shortlist', () => {
  it('finds laptops, gives a verdict on the first pick and adds it to the cart with its receipt', async () => {
    const bodies = {}
    vi.spyOn(globalThis, 'fetch').mockImplementation((url, options = {}) => {
      const key = url.split('/').pop()
      bodies[key] = options.body ? JSON.parse(options.body) : null
      const body = { research: RESEARCH, decide: DECISION, items: { items: [] } }[key]
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
    })
    render(
      <MemoryRouter>
        <Shortlist sessionId="s1" />
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Find laptops' }))
    expect(
      await screen.findByText(/2 of 12 laptops in the catalogue fit. Left out: 3 over budget./),
    ).toBeInTheDocument()
    expect(screen.getByText(/No source yet for: Battery/)).toBeInTheDocument()
    expect(screen.getByText(/Sources disagree on: Memory/)).toBeInTheDocument()
    expect(screen.getByText('Price not checked')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Give a verdict' })).toBeDisabled()

    fireEvent.click(screen.getByRole('checkbox', { name: /Slim 5/ }))
    fireEvent.click(screen.getByRole('checkbox', { name: /Slim 3/ }))
    expect(screen.getByText('Verdict on this')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Compare 2 and give a verdict' }))
    expect(await screen.findByRole('heading', { name: DECISION.explanation.headline })).toBeInTheDocument()
    expect(bodies.decide).toEqual({ variant_ids: ['v1', 'v2'], selected_variant_id: 'v1' })
    expect(screen.getByText('Verdict, score and explanation from NIRNAY’s rules.')).toBeInTheDocument()
    expect(screen.getByText('58.5/100 · medium confidence')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open the decision receipt' })).toHaveAttribute('href', '/receipts/r1')

    fireEvent.click(screen.getByRole('button', { name: 'Add to cart anyway' }))
    expect(await screen.findByRole('link', { name: 'Added. Review your cart' })).toHaveAttribute('href', '/cart')
    expect(bodies.items).toEqual({ variant_id: 'v1', receipt_id: 'r1' })
  })
})
