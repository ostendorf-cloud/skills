// SPDX-License-Identifier: Apache-2.0

import { expect, test, type Page } from '@playwright/test'

const english = {
  prefix: '', title: 'Install the skills', sidebar: 'Documentation',
  breadcrumb: 'Breadcrumb', section: 'Getting started', pagination: 'Page navigation',
  first: 'What skills are', last: 'Comparison', previous: 'Previous', next: 'Next',
  language: 'Change language', choice: 'Deutsch', search: 'Search', close: 'Close',
}
const german = {
  prefix: 'de-DE/', title: 'Die Skills installieren', sidebar: 'Dokumentation',
  breadcrumb: 'Navigationspfad', section: 'Erste Schritte', pagination: 'Seitennavigation',
  first: 'Was Skills sind', last: 'Vergleich', previous: 'Zurück', next: 'Weiter',
  language: 'Sprache wechseln', choice: 'English (US)', search: 'Suchen', close: 'Schließen',
}

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false })
  for (const [route, destination, title] of [
    ['', 'getting-started/what-are-skills/', english.first],
    ['de-DE/', 'de-DE/getting-started/what-are-skills/', german.first],
    ['en-US/', 'getting-started/what-are-skills/', english.first],
    ['en-US/getting-started/install/', 'getting-started/install/', english.title],
  ]) {
    test(`redirect from ./${route}`, async ({ page }) => {
      await page.goto('./' + route)
      await expect(page).toHaveURL('./' + destination)
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(title)
    })
  }
})

async function checkArticle(page: Page, base: string, labels: typeof english) {
  const section = base + labels.prefix + 'getting-started/'
  await expect(page).toHaveURL(section + 'install/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(labels.title)
  const navigation = (name: string) => page.getByRole('navigation', { name, exact: true })
  const link = (nav: string, name: string) => navigation(nav).getByRole('link', { name, exact: true })
  await expect(link(labels.sidebar, labels.title)).toHaveAttribute('href', section + 'install/')
  await expect(link(labels.breadcrumb, labels.section)).toHaveAttribute('href', section + 'what-are-skills')
  await expect(link(labels.breadcrumb, labels.title)).toBeVisible()
  await expect(link(labels.pagination, labels.previous + ' ' + labels.first)).toHaveAttribute('href', section + 'what-are-skills/')
  const next = link(labels.pagination, labels.next + ' ' + labels.last)
  await expect(next).toHaveAttribute('href', section + 'compare/')
  return next
}

for (const start of [english, german]) {
  test(`switch twice from ${start.title}`, async ({ page, baseURL }) => {
    const base = new URL(baseURL!).pathname
    await page.goto('./' + (start.prefix || 'en-US/') + 'getting-started/install/')
    await expect(page).toHaveURL(base + start.prefix + 'getting-started/install/')
    const documentStart = await page.evaluate(() => performance.timeOrigin)
    for (const labels of [start, start === english ? german : english]) {
      await checkArticle(page, base, labels)
      await page.getByRole('button', { name: labels.language }).click()
      await page.getByRole('menuitem', { name: labels.choice }).click()
    }
    const next = await checkArticle(page, base, start)
    expect(await page.evaluate(() => performance.timeOrigin)).toBe(documentStart)
    await next.click()
    await expect(page).toHaveURL(base + start.prefix + 'getting-started/compare/')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(start.last)
  })

  test(`search for ${start.first}`, async ({ page }) => {
    await page.goto('./' + start.prefix + 'getting-started/install/')
    await page.getByRole('button', { name: new RegExp('^' + start.search) }).click()
    await page.getByRole('textbox').fill(start.first)
    await page.getByRole('option', { name: new RegExp('^' + start.first + ' ') }).first().click()
    await expect(page).toHaveURL('./' + start.prefix + 'getting-started/what-are-skills/')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(start.first)
  })
}

test.describe('on a phone', () => {
  test.use({ viewport: { width: 390, height: 844 } })
  for (const labels of [english, german]) {
    test(`the policy allows the style of the drawer on ${labels.title}`, async ({ page }) => {
      const violations: string[] = []
      await page.exposeFunction('reportViolation', (text: string) => violations.push(text))
      await page.addInitScript(() => {
        document.addEventListener('securitypolicyviolation', (event) => {
          const { reportViolation } = window as unknown as { reportViolation: (text: string) => void }
          reportViolation(`${event.effectiveDirective} ${event.blockedURI} ${event.disposition}`)
        })
      })
      const response = await page.goto('./' + labels.prefix + 'getting-started/install/')
      const policy = response!.headers()['content-security-policy']
      expect(policy).toMatch(/style-src [^;]*'sha256-/)
      expect(policy).not.toContain("'unsafe-inline'")

      await page.getByRole('button', { name: new RegExp('^' + labels.search) }).click()
      const drawer = page.getByRole('dialog', { name: labels.search })
      await expect(drawer).toBeVisible()
      // Only the style that vaul-vue adds sets this property on the drawer.
      await expect.soft(drawer).toHaveCSS('touch-action', 'none')
      await drawer.getByRole('button', { name: labels.close, exact: true }).click()
      await expect(drawer).toBeHidden()
      expect(violations.filter((text) => text.startsWith('style-src'))).toEqual([])
    })
  }
})

test('normalize a prefixed history entry without reloading', async ({ page, baseURL }) => {
  await page.goto('./getting-started/compare/')
  await page.getByRole('button', { name: english.language }).click()
  await expect(page.getByRole('menuitem', { name: english.choice })).toBeVisible()
  await page.keyboard.press('Escape')
  const started = await page.evaluate((base) => {
    const current = location.href
    history.pushState(history.state, '', base + 'en-US/getting-started/install/?from=history#codex-plugin')
    history.pushState(history.state, '', current)
    history.back()
    return performance.timeOrigin
  }, baseURL!)
  await expect(page).toHaveURL('./getting-started/install/?from=history#codex-plugin')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(english.title)
  expect(await page.evaluate(() => performance.timeOrigin)).toBe(started)
})
