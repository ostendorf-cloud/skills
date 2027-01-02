// SPDX-License-Identifier: Apache-2.0

import { readFileSync } from 'node:fs'
import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'

// The groups and the example are the ones of the repository: `task catalog` writes them.
const catalog = JSON.parse(
  readFileSync(new URL('../content/catalog.json', import.meta.url), 'utf8'),
) as { skills: number; groups: { name: string; count: number; skills: string[] }[] }

const locales = [
  {
    code: 'en-US',
    ownerSkills: 'Ostendorf Cloud publishes its own rules for agents working on its repositories and services.',
    heading: /Conventions for coding agents/,
    home: 'skills, to the top of the page',
    theme: 'Theme',
    docs: 'Documentation',
    language: /^Language/,
    flagMark: '#3c3b6e',
    cli: 'skills CLI',
    imprint: 'Imprint',
    dispute: 'dispute resolution proceedings',
    privacy: 'Privacy policy',
    cloudflare: 'The provider is Cloudflare, Inc., 101 Townsend Street, San Francisco, CA 94107, USA. A data processing agreement is in place with Cloudflare. Cloudflare is certified under the EU-US Data Privacy Framework. In addition, the standard contractual clauses of the European Commission apply.',
    sections: ['Hosting on our own hardware', 'Information about the controller', 'Local storage', 'Server log files', 'Inquiry by email or phone'],
    compare: 'Next to what you might use instead',
  },
  {
    code: 'de-DE',
    ownerSkills: 'Ostendorf Cloud veröffentlicht eigene Regeln für Agenten, die an den Repositories und Diensten von Ostendorf Cloud arbeiten.',
    heading: /Konventionen für Coding-Agenten/,
    home: 'skills, zum Seitenanfang',
    theme: 'Darstellung',
    docs: 'Dokumentation',
    language: /^Sprache/,
    flagMark: '#dd0000',
    cli: 'skills CLI',
    imprint: 'Impressum',
    dispute: 'Streitbeilegungsverfahren',
    privacy: 'Datenschutzerklärung',
    cloudflare: 'Anbieter ist die Cloudflare, Inc., 101 Townsend Street, San Francisco, CA 94107, USA. Mit Cloudflare besteht ein Vertrag über Auftragsverarbeitung. Cloudflare ist nach dem EU-US Data Privacy Framework zertifiziert. Ergänzend gelten die Standardvertragsklauseln der EU-Kommission.',
    sections: ['Hosting auf eigener Hardware', 'Hinweis zur verantwortlichen Stelle', 'Lokaler Speicher', 'Server-Log-Dateien', 'Anfrage per E-Mail oder Telefon'],
    compare: 'skills und die Alternativen',
  },
]

// Use the same checks for the navigation response and the live page. Count the wrappers
// too, since an empty wrapper still takes up space in the layout.
async function checkActions(page: Page, locale: typeof locales[number], enabled: boolean, html?: string) {
  const prefix = locale.code === 'en-US' ? '' : '/' + locale.code
  const docs = (path: string) => enabled ? [`https://docs.example.com${prefix}${path}`] : []
  const actions = await page.evaluate((source) => {
    const doc = source === undefined ? document : new DOMParser().parseFromString(source, 'text/html')
    const links = (element: Element, selector = ':scope > a') =>
      Array.from(element.querySelectorAll(selector), (a) => a.getAttribute('href'))
    const intro = doc.querySelector('h1')!.parentElement!
    const hero = intro.closest('section')!.lastElementChild!
    const example = doc.querySelector('#example')!.parentElement!.parentElement!
    const compare = doc.querySelector('#compare')!.parentElement!.parentElement!
    return {
      ownerSkills: Array.from(intro.querySelectorAll('a[href="https://my-skills.ostendorf.cloud/"]'), (a) => a.textContent),
      hero: links(hero),
      heroItems: hero.childElementCount,
      example: links(example, ':scope > div:nth-child(2) > a'),
      exampleItems: example.childElementCount,
      compare: links(compare, ':scope > div:nth-child(2) > a'),
      compareItems: Array.from(compare.children, (child) => child.tagName),
      groups: Array.from(doc.querySelectorAll('section[aria-labelledby="catalog"] li'), (card) => ({
        name: card.querySelector('h3')!.textContent,
        skills: Array.from(card.querySelectorAll('p span'), (skill) => skill.textContent),
        links: links(card),
      })),
    }
  }, html)
  expect(actions).toEqual({
    ownerSkills: [locale.ownerSkills],
    hero: [...docs('/getting-started/install/'), 'https://github.com/example/skills'],
    heroItems: enabled ? 2 : 1,
    example: docs('/guides/write-a-skill/'),
    exampleItems: enabled ? 2 : 1,
    compare: docs('/getting-started/compare/'),
    compareItems: enabled ? ['DIV', 'DIV', 'H3', 'UL'] : ['DIV', 'H3', 'UL'],
    groups: catalog.groups.map(({ name, skills }) => ({ name, skills, links: docs(`/catalog/${name}/`) })),
  })
  if (html !== undefined) return

  await expect(page.getByRole('link', { name: locale.ownerSkills })).toBeVisible()
  await expect(page.getByRole('heading', { level: 2, name: locale.compare })).toBeVisible()
  await expect(page.locator('section:has(h1)').getByRole('link').last()).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0)
  const cards = page.locator('section[aria-labelledby="catalog"]')
  await expect(cards.getByRole('heading', { level: 3 })).toHaveCount(catalog.groups.length)
  const overlays = cards.getByRole('link')
  await expect(overlays).toHaveCount(enabled ? catalog.groups.length : 0)
  const coverage = await overlays.evaluateAll((anchors) => anchors.map((anchor) => {
    const card = anchor.closest('li')!.getBoundingClientRect()
    const link = anchor.getBoundingClientRect()
    const edges = ['top', 'left', 'bottom', 'right'] as const
    return edges.every((edge) => Math.abs(card[edge] - link[edge]) <= 1)
  }))
  expect(coverage).not.toContain(false)
}

for (const locale of locales) {
  test.describe(locale.code, () => {
    test('shows the headline, a real skill and no accessibility finding', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(locale.heading)
      await expect(page.getByText('name: commit')).toBeVisible()
      await expect(
        page.getByText('claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills').first(),
      ).toBeVisible()
      const result = await new AxeBuilder({ page }).analyze()
      expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([])
    })

    test('shows the commands of each program on its tab', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      const programs = [
        ['Claude Code', 'claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills'],
        ['Codex', 'codex plugin add ostendorf-cloud-skills@ostendorf-cloud-skills'],
        ['Antigravity', 'agy plugin install https://github.com/ostendorf-cloud/skills'],
      ] as const
      for (const [name, command] of programs) {
        const tab = page.getByRole('tab', { name, exact: true })
        await expect(async () => {
          await tab.click()
          await expect(tab).toHaveAttribute('aria-selected', 'true', { timeout: 1000 })
        }).toPass({ timeout: 15_000 })
        await expect(page.getByRole('tabpanel').locator('pre')).toContainText(command)
      }
    })

    test('switches the way to install and keeps the choice', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      await expect(async () => {
        await page.getByRole('tab', { name: locale.cli }).click()
        await expect(page.getByRole('tab', { name: locale.cli })).toHaveAttribute('aria-selected', 'true', {
          timeout: 1000,
        })
      }).toPass({ timeout: 15_000 })
      await expect(page.getByText('npx skills add ostendorf-cloud/skills')).toHaveCount(1)
      await page.reload()
      await expect(page.getByRole('tab', { name: locale.cli })).toHaveAttribute('aria-selected', 'true')
      await expect(page.getByText('npx skills add ostendorf-cloud/skills')).toHaveCount(1)
    })

    test('links to the comparison page of the documentation in the language of the page', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      await expect(page.getByRole('heading', { level: 2, name: locale.compare })).toBeVisible()
      const prefix = locale.code === 'en-US' ? '' : `/${locale.code}`
      await expect(page.locator('a[href$="/getting-started/compare/"]')).toHaveAttribute(
        'href',
        `https://docs.example.com${prefix}/getting-started/compare/`,
      )
    })

    test('lists every group of the repository with its count', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      const cards = page.getByRole('listitem').filter({ has: page.getByRole('heading', { level: 3 }) })
      await expect(page.getByRole('heading', { level: 3 }).filter({ hasText: /^[a-z]+$/ })).toHaveCount(
        catalog.groups.length,
      )
      for (const group of catalog.groups) {
        await expect(cards.filter({ hasText: group.name }).first()).toContainText(String(group.count))
      }
      await expect(page.locator('p', { hasText: new RegExp(`^\\s*${catalog.skills} skills? · Apache`, 'i') })).toBeVisible()
    })

    for (const width of [360, 1440]) {
      for (const enabled of [true, false]) {
        for (const colorScheme of ['light', 'dark'] as const) {
          test(`hydrates with documentation ${enabled ? 'enabled' : 'disabled'} at ${width}px in ${colorScheme} mode`, async ({ page, baseURL }) => {
            const origin = enabled ? baseURL : `http://127.0.0.1:${process.env.LANDING_NO_DOCS_PORT}`
            const messages: string[] = []
            page.on('console', (message) => {
              if (['warning', 'error'].includes(message.type())) messages.push(message.text())
            })
            page.on('pageerror', (error) => messages.push(error.message))
            await page.emulateMedia({ colorScheme })
            await page.setViewportSize({ width, height: 900 })
            const response = await page.goto(`${origin}/${locale.code}/`, { waitUntil: 'networkidle' })
            await checkActions(page, locale, enabled, await response!.text())
            await expect(page.getByRole('heading', { level: 1 })).toHaveText(locale.heading)
            await checkActions(page, locale, enabled)

            const next = locales.find((item) => item.code !== locale.code)!
            await page.getByRole('button', { name: locale.language }).click()
            await page.getByRole('menuitemradio', { name: next.code === 'de-DE' ? 'Deutsch' : 'English' }).click()
            await expect(page).toHaveURL(`${origin}/${next.code}/`)
            await expect(page.getByRole('heading', { level: 1 })).toHaveText(next.heading)
            await checkActions(page, next, enabled)
            expect(messages).toEqual([])
          })
        }
      }

      test(`keeps documentation beside the name at ${width}px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 900 })
        await page.goto(`/${locale.code}/`, { waitUntil: 'networkidle' })
        const header = page.getByRole('banner')
        const links = header.getByRole('link')
        const buttons = header.getByRole('button')
        const items = links.or(buttons)
        const docs = header.getByRole('link', { name: locale.docs, exact: true })
        const prefix = locale.code === 'en-US' ? '' : `/${locale.code}`

        await expect(items).toHaveCount(5)
        await expect(items.nth(0)).toHaveAccessibleName(locale.home)
        await expect(links.first()).toHaveAttribute('href', `/${locale.code}/`)
        await expect(items.nth(1)).toHaveAccessibleName(locale.docs)
        await expect(docs).toBeVisible()
        await expect(docs).toHaveAttribute('href', `https://docs.example.com${prefix}/`)
        await expect(items.nth(2)).toHaveAccessibleName(locale.language)
        await expect(buttons.first().locator('svg[aria-hidden="true"]')).toHaveCount(1)
        await expect(buttons.first().locator(`svg rect[fill="${locale.flagMark}"]`)).toHaveCount(1)
        await expect(items.nth(3)).toHaveAccessibleName(locale.theme)
        await expect(items.nth(4)).toHaveAccessibleName(/GitHub|Repository/)
        await expect(links.last()).toHaveAttribute('href', 'https://github.com/example/skills')

        const boxes = await items.evaluateAll((nodes) =>
          nodes.map((node) => {
            const { left, right, top, height } = node.getBoundingClientRect()
            return { left, right, center: top + height / 2 }
          }),
        )
        const home = boxes[0]!
        for (const [index, box] of boxes.slice(1).entries()) {
          expect(Math.abs(box.center - home.center)).toBeLessThan(2)
          const gap = box.left - boxes[index]!.right
          expect(gap).toBeGreaterThanOrEqual(0)
          // Only the space between documentation and the language switch should grow.
          if (index !== 1) expect(gap).toBeLessThanOrEqual(24)
        }
        expect(boxes[2]!.left).toBeGreaterThan(width / 2)
        expect(width - boxes[4]!.right).toBeCloseTo(home.left, 0)
      })
    }

    test('links the groups to the documentation in the language of the page', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      const prefix = locale.code === 'en-US' ? '' : `/${locale.code}`
      const first = catalog.groups[0]!.name
      const path = `/catalog/${first}/`
      await expect(page.locator(`a[href$="${path}"]`)).toHaveAttribute(
        'href',
        `https://docs.example.com${prefix}${path}`,
      )
    })

    test('shows the operator and the note on dispute resolution on the imprint', async ({ page }) => {
      await page.goto(`/${locale.code}/imprint/`)
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(locale.imprint)
      await expect(page.getByRole('main').getByText('Erika Example').first()).toBeVisible()
      await expect(page.getByRole('main')).toContainText(locale.dispute)
      const result = await new AxeBuilder({ page }).analyze()
      expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([])
    })

    test('shows the sections of the privacy page, without an accessibility finding', async ({ page }) => {
      await page.goto(`/${locale.code}/privacy/`)
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(locale.privacy)
      for (const section of locale.sections) {
        await expect(page.getByRole('heading', { level: 2, name: section })).toBeVisible()
      }
      await expect(page.getByRole('main')).toContainText('skills_install')
      const result = await new AxeBuilder({ page }).analyze()
      expect(result.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([])
    })

    for (const enabled of [true, false]) {
      test(`${enabled ? 'names' : 'leaves out'} the contract with Cloudflare when its setting is ${enabled ? 'on' : 'off'}`, async ({ page, baseURL }) => {
        // The server without the documentation is the one with the setting for Cloudflare.
        const origin = enabled ? `http://127.0.0.1:${process.env.LANDING_NO_DOCS_PORT}` : baseURL
        await page.goto(`${origin}/${locale.code}/privacy/`)
        await expect(page.getByRole('heading', { level: 1 })).toHaveText(locale.privacy)
        const main = page.getByRole('main')
        await expect(main.getByText(locale.cloudflare, { exact: true })).toHaveCount(enabled ? 1 : 0)
        if (!enabled) await expect(main).not.toContainText('Cloudflare')
      })
    }

    test.describe('with this language in the browser', () => {
      test.use({ locale: locale.code })

      for (const path of ['imprint', 'privacy']) {
        test(`/${path}/ leads to it`, async ({ page }) => {
          await page.goto(`/${path}/`)
          await expect(page).toHaveURL(new RegExp(`/${locale.code}/${path}/$`))
        })
      }
    })

    test('logs nothing and never scrolls sideways at 360 pixels', async ({ page }) => {
      const messages: string[] = []
      page.on('console', (message) => messages.push(message.text()))
      page.on('pageerror', (error) => messages.push(error.message))
      await page.setViewportSize({ width: 360, height: 900 })
      for (const path of ['', 'imprint/', 'privacy/']) {
        await page.goto(`/${locale.code}/${path}`)
        await page.waitForLoadState('networkidle')
        const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        expect(sideways, path).toBeLessThanOrEqual(0)
      }
      expect(messages).toEqual([])
    })

    test('links to the imprint and not to a privacy policy that is not set', async ({ page }) => {
      await page.goto(`/${locale.code}/`)
      const footer = page.getByRole('contentinfo')
      await expect(footer.getByRole('link', { name: /Imprint|Impressum/ })).toHaveAttribute(
        'href',
        'https://example.com/imprint',
      )
      await expect(footer.getByRole('link', { name: /Privacy|Datenschutz/ })).toHaveCount(0)
    })
  })
}

test('a choice of language is stored, the root address follows it and there is no cookie', async ({
  page,
  context,
}) => {
  await page.goto('/en-US/')
  // The page is prerendered, so a click before the page has loaded opens nothing: try again until it does.
  await expect(async () => {
    await page.getByRole('button', { name: /^Language/ }).click()
    await expect(page.getByRole('menuitemradio', { name: 'Deutsch' })).toBeVisible({ timeout: 1000 })
  }).toPass({ timeout: 15_000 })
  await page.getByRole('menuitemradio', { name: 'Deutsch' }).click()
  await expect(page).toHaveURL(/\/de-DE\/$/)
  expect(await page.evaluate(() => localStorage.getItem('ui-locale'))).toBe('de-DE')
  await page.goto('/')
  await expect(page).toHaveURL(/\/de-DE\/$/)
  expect(await context.cookies()).toEqual([])
})

test('the color mode control switches to dark and keeps the choice', async ({ page }) => {
  await page.goto('/en-US/')
  // The page is prerendered, so a click before the page has loaded opens nothing: try again until it does.
  await expect(async () => {
    await page.getByRole('button', { name: /^Theme/ }).click()
    await expect(page.getByRole('menuitemradio', { name: 'Dark' })).toBeVisible({ timeout: 1000 })
  }).toPass({ timeout: 15_000 })
  await page.getByRole('menuitemradio', { name: 'Dark' }).click()
  await expect(page.locator('html.dark')).toHaveCount(1)
  await page.reload()
  await expect(page.locator('html.dark')).toHaveCount(1)
})

test('the root page leads to the language of the browser without a redirect', async ({ page }) => {
  const paths: string[] = []
  page.on('request', (request) => {
    if (request.isNavigationRequest()) paths.push(new URL(request.url()).pathname)
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Conventions for coding agents/)
  expect(paths).toEqual(['/', '/en-US/'])
})

test('an unknown address answers 404 with the page of the site', async ({ page }) => {
  const response = await page.goto('/no-such-page')
  expect(response?.status()).toBe(404)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
})

// No text may be cut off: a code block wraps its long lines, and the page never scrolls sideways.
for (const width of [1440, 360]) {
  for (const locale of ['en-US', 'de-DE']) {
    test(`no code block hides text at ${width} pixels in ${locale}`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 })
      await page.goto(`/${locale}/`)
      const blocks = await page.locator('pre').evaluateAll((nodes) =>
        nodes.map((node) => ({
          text: (node.textContent ?? '').slice(0, 30),
          hidden: node.scrollWidth - node.clientWidth,
        })),
      )
      expect(blocks.length).toBeGreaterThanOrEqual(2)
      expect(blocks.filter((block) => block.hidden > 1)).toEqual([])
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
      expect(sideways).toBeLessThanOrEqual(0)
    })
  }
}
