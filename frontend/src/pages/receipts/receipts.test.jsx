import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import ReceiptPage from './ReceiptPage.jsx'
import ReceiptsPage from './ReceiptsPage.jsx'

const RECEIPT = {
  id: 'r1',
  session_id: 's1',
  created_at: '2026-12-11T18:00:00Z',
  changes_since: ['Price changed from ₹60,000 to ₹64,990.'],
  content: {
    rules_version: 'decision-rules-1',
    requirements: { primary_use: 'programming', budget_max_inr: 70000 },
    product: { variant_id: 'v1', sku: 'SKU-A', name: 'Lenovo IdeaPad Slim 5 14IMH9 (16GB)', merchant: null },
    specifications: [
      { key: 'processor', label: 'Processor', value: null },
      { key: 'ram_gb', label: 'Memory', value: '16 GB' },
    ],
    requirement_checks: [
      { key: 'budget', label: 'Within budget', target: '≤ ₹70,000', status: 'met', actual: '₹60,000' },
      { key: 'weight', label: 'Easy to carry', target: '≤ 1.5 kg', status: 'unknown', actual: 'unknown' },
    ],
    advantages: ['Best memory in this comparison (16 GB)'],
    disadvantages: [],
    risks: ["The price on record is no source; check today's price"],
    price: { listed_price: '60000.00', price_evidence: 'no source', value_points: '7.5', value_weight: 15, note: '' },
    score_components: [
      {
        key: 'value',
        label: 'Value for money',
        weight: 15,
        points: '7.5',
        reasons: ['₹60,000, within budget'],
        missing: [],
      },
    ],
    limitations: [],
    alternatives: [{ variant_id: 'v2', sku: 'SKU-B', name: 'Lenovo IdeaPad Slim 5 (8GB)', score: '31.0' }],
    evidence_sources: [
      {
        claim: 'ram_gb',
        label: 'Memory',
        value: '16',
        source_name: 'Lenovo PSREF',
        source_url: 'https://psref.lenovo.com/',
        retrieved_at: '2026-12-01T00:00:00Z',
        status: 'verified',
      },
    ],
    missing_information: ['processor'],
    verdict: {
      verdict: 'WAIT',
      selected_variant_id: 'v1',
      selected_sku: 'SKU-A',
      alternative_variant_id: null,
      alternative_sku: null,
      score: '48.5',
      confidence: 'low',
      reasons: [{ rule: 'price_not_current', detail: "The price on record is no source; check today's price" }],
      missing_evidence: ['processor'],
    },
    explanation: {
      headline: 'SKU-A could fit, but wait until the open points are checked.',
      why: 'Price not checked.',
      compromises: [],
      missing_information: [],
    },
    explanation_source: 'template',
  },
}

function respond(routes) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
    const match = Object.entries(routes).find(([path]) => url.endsWith(path))
    const [status, body] = match
      ? match[1]
      : [404, { error: { code: 'not_found', message: 'Decision receipt not found.' } }]
    return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) })
  })
}

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/receipts" element={<ReceiptsPage />} />
        <Route path="/receipts/:id" element={<ReceiptPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => localStorage.setItem('nirnay.accessToken', 'tok'))
afterEach(() => vi.restoreAllMocks())

describe('decision receipts', () => {
  it('lists saved receipts with their verdicts', async () => {
    respond({
      '/receipts': [
        200,
        [
          {
            id: 'r1',
            verdict: 'WAIT',
            created_at: RECEIPT.created_at,
            product_name: 'Lenovo IdeaPad Slim 5',
            score: '48.5',
          },
        ],
      ],
    })
    renderAt('/receipts')
    expect(await screen.findByText('Lenovo IdeaPad Slim 5')).toBeInTheDocument()
    expect(screen.getByText('WAIT')).toHaveClass('stamp--wait')
    expect(screen.getByRole('link', { name: /Lenovo IdeaPad Slim 5/ })).toHaveAttribute('href', '/receipts/r1')
  })

  it('shows an empty state with a way forward', async () => {
    respond({ '/receipts': [200, []] })
    renderAt('/receipts')
    expect(await screen.findByText(/No receipts yet/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Find a laptop' })).toHaveAttribute('href', '/assistant')
  })

  it('shows the full receipt, unknowns and what changed since', async () => {
    respond({ '/receipts/r1': [200, RECEIPT] })
    renderAt('/receipts/r1')
    expect(await screen.findByRole('heading', { name: /could fit, but wait/ })).toBeInTheDocument()
    expect(screen.getByText(/Price changed from ₹60,000 to ₹64,990/)).toBeInTheDocument()
    expect(screen.getByText('Unknown')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Lenovo PSREF' })).toHaveAttribute('href', 'https://psref.lenovo.com/')
    expect(screen.getByText('Written from the computed result by fixed rules.')).toBeInTheDocument()
    expect(screen.getByText('16 GB')).toBeInTheDocument()
  })

  it('prints the receipt', async () => {
    respond({ '/receipts/r1': [200, RECEIPT] })
    const print = vi.spyOn(window, 'print').mockImplementation(() => {})
    renderAt('/receipts/r1')
    ;(await screen.findByRole('button', { name: 'Print or save as PDF' })).click()
    expect(print).toHaveBeenCalledOnce()
  })

  it('reports a receipt that cannot be opened', async () => {
    respond({})
    renderAt('/receipts/missing')
    expect(await screen.findByText('Decision receipt not found.')).toBeInTheDocument()
  })
})
