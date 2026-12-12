import { useState } from 'react'
import Button from '../../components/ui/Button.jsx'
import { CUSTOMER_TYPES, LEVELS, ML_WORKLOADS, OPERATING_SYSTEMS, USES } from './options.js'
import './RequirementsForm.css'

const NOT_STATED = ''
const SOURCE_TEXT = {
  customer_edit: 'Last changed by you',
  customer_form: 'Filled in by you. Budget and main use are needed; leave the rest as Not stated if it does not matter.',
}

function Select({ label, value, options, onChange }) {
  return (
    <label className="req-field">
      <span className="req-field__label">{label}</span>
      <select
        className={`req-field__control${value == null ? ' req-field__control--empty' : ''}`}
        value={value ?? NOT_STATED}
        onChange={(e) => onChange(e.target.value === NOT_STATED ? null : e.target.value)}
      >
        <option value={NOT_STATED}>Not stated</option>
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </label>
  )
}

function toBrands(text) {
  return text
    .split(',')
    .map((b) => b.trim())
    .filter(Boolean)
    .slice(0, 5)
}

export default function RequirementsForm({ initial, source, saving, onSave, submitLabel = 'Save corrections' }) {
  const [draft, setDraft] = useState(initial)
  const [brandText, setBrandText] = useState((initial.preferred_brands || []).join(', '))
  const dirty =
    JSON.stringify({ ...draft, preferred_brands: toBrands(brandText) }) !==
    JSON.stringify({ ...initial, preferred_brands: initial.preferred_brands || [] })

  const set = (key) => (value) => setDraft({ ...draft, [key]: value })

  function toggleUse(use) {
    const current = draft.secondary_uses || []
    set('secondary_uses')(current.includes(use) ? current.filter((u) => u !== use) : [...current, use])
  }

  function handleSubmit(event) {
    event.preventDefault()
    onSave({ ...draft, preferred_brands: toBrands(brandText) })
  }

  const gpuValue = draft.needs_dedicated_gpu == null ? null : draft.needs_dedicated_gpu ? 'yes' : 'no'

  return (
    <form className="req-form" onSubmit={handleSubmit}>
      <div className="req-form__head">
        <h2>Your requirements</h2>
        <p className="req-form__source">
          {SOURCE_TEXT[source] ?? 'Read from your words. Correct anything that is wrong.'}
        </p>
      </div>

      <label className="req-field">
        <span className="req-field__label">Budget (₹, maximum)</span>
        <input
          className={`req-field__control num${draft.budget_max_inr == null ? ' req-field__control--empty' : ''}`}
          type="number"
          inputMode="numeric"
          min="10000"
          max="1000000"
          step="1000"
          placeholder="Not stated"
          value={draft.budget_max_inr ?? ''}
          onChange={(e) => set('budget_max_inr')(e.target.value === '' ? null : Number(e.target.value))}
        />
      </label>

      <Select label="Main use" value={draft.primary_use} options={USES} onChange={set('primary_use')} />

      <fieldset className="req-field req-uses">
        <legend className="req-field__label">Also used for</legend>
        {USES.filter(([key]) => key !== draft.primary_use).map(([key, text]) => (
          <label key={key} className="req-uses__option">
            <input type="checkbox" checked={(draft.secondary_uses || []).includes(key)} onChange={() => toggleUse(key)} />
            {text}
          </label>
        ))}
      </fieldset>

      <div className="req-form__grid">
        <Select label="You are" value={draft.customer_type} options={CUSTOMER_TYPES} onChange={set('customer_type')} />
        <Select label="Machine learning" value={draft.ml_workload} options={ML_WORKLOADS} onChange={set('ml_workload')} />
        <Select
          label="Dedicated graphics card"
          value={gpuValue}
          options={[
            ['yes', 'Needed'],
            ['no', 'Not needed'],
          ]}
          onChange={(v) => set('needs_dedicated_gpu')(v == null ? null : v === 'yes')}
        />
        <Select label="Light to carry" value={draft.portability_importance} options={LEVELS} onChange={set('portability_importance')} />
        <Select label="Battery life" value={draft.battery_importance} options={LEVELS} onChange={set('battery_importance')} />
        <Select label="Operating system" value={draft.operating_system} options={OPERATING_SYSTEMS} onChange={set('operating_system')} />
      </div>

      <label className="req-field">
        <span className="req-field__label">Preferred brands</span>
        <input
          className="req-field__control"
          placeholder="Not stated (for example Lenovo, HP)"
          value={brandText}
          onChange={(e) => setBrandText(e.target.value)}
        />
      </label>

      <Button type="submit" variant="secondary" loading={saving} disabled={!dirty}>
        {submitLabel}
      </Button>
    </form>
  )
}
