import { expect, test } from '@playwright/test'

// One customer from sign-up to an owned laptop, against the real backend and the seeded catalogue.
// The seeded HP Victus 15 has a dated price of ₹79,490 from a named source and 5 units in the sandbox
// store, so it can be bought in the sandbox. Nothing here touches a real shop or moves money.
test('a customer finds, decides, pays in the sandbox and tracks a laptop', async ({ page }) => {
  const email = `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`

  await page.goto('/register')
  await page.getByLabel('Full name').fill('Asha Verma')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill('e2e-pass-1234')
  await page.getByRole('button', { name: /create account/i }).click()
  await expect(page).toHaveURL(/\/dashboard/)

  // Requirements from the form, so the run does not depend on Gemini.
  await page.goto('/assistant')
  await page.getByRole('button', { name: 'Fill in a form instead' }).click()
  await page.getByLabel('Budget (₹, maximum)').fill('100000')
  await page.getByLabel('Main use').selectOption('gaming')
  await page.getByRole('button', { name: 'Use these requirements' }).click()
  await expect(page.getByText('Requirements complete')).toBeVisible()

  await page.getByRole('button', { name: 'Find laptops' }).click()
  const victus = page.locator('.candidate', { hasText: 'HP Victus 15' })
  await expect(victus).toContainText('₹79,490')
  await victus.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Give a verdict' }).click()
  const verdict = page.locator('.verdict')
  await expect(verdict.locator('.stamp')).toHaveText(/BUY|WAIT|ALTERNATIVE|AVOID/)
  await expect(verdict.getByRole('link', { name: 'Open the decision receipt' })).toHaveAttribute('href', /\/receipts\//)

  await verdict.getByRole('button', { name: /Add to cart/ }).click()
  await verdict.getByRole('link', { name: 'Added. Review your cart' }).click()
  await expect(page.getByText(/HP Victus 15/).first()).toBeVisible()

  await page.getByRole('link', { name: 'Review order' }).click()
  await expect(page.getByRole('note')).toContainText('sandbox')
  const acknowledge = page.getByLabel(/I have seen the price changes/)
  if (await acknowledge.isVisible()) await acknowledge.check()
  await page.getByRole('button', { name: /Approve sandbox order of ₹79,490/ }).click()
  await page.getByRole('button', { name: 'Pay ₹79,490 in sandbox' }).click()
  await expect(page.getByRole('heading', { name: 'Sandbox order confirmed' })).toBeVisible()
  await expect(page.getByText(/SBX-/).first()).toBeVisible()

  await page.goto('/orders')
  await expect(page.getByText('Confirmed')).toBeVisible()
  await page.getByRole('link', { name: /HP Victus 15/ }).click()
  // The seed has no warranty source for this laptop, so NIRNAY says it does not know.
  await expect(page.locator('.cover--unknown').first()).toContainText('No source we hold states the warranty')

  await page.goto('/dashboard')
  await expect(page.getByRole('heading', { name: 'What you own' })).toBeVisible()
  await expect(page.locator('.owned__card')).toContainText('HP Victus 15')
  await expect(page.getByRole('heading', { name: 'Check these' })).toBeVisible()
})
