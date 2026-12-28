// SPDX-License-Identifier: Apache-2.0

import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fixRedirects, withBase } from '../build/redirect-base.ts'

const base = '/__ss_base__/'
const redirect = (target: string) =>
  `<!DOCTYPE html><html><head><script>location.replace("${target}"+location.search+location.hash)</script><meta http-equiv="refresh" content="0; url=${target}"></head></html>`

test('withBase puts the base path in front of both targets', () => {
  assert.equal(withBase(redirect('/guides/x'), base), redirect('/__ss_base__/guides/x'))
  assert.equal(withBase(redirect('/de-DE/guides/x'), base), redirect('/__ss_base__/de-DE/guides/x'))
})

test('withBase adds the base path once and nothing for the root', () => {
  const fixed = redirect('/__ss_base__/guides/x')
  assert.equal(withBase(fixed, base), fixed)
  assert.equal(withBase(redirect('/guides/x'), '/'), redirect('/guides/x'))
})

test('withBase leaves a page alone that only shows such code', () => {
  const page = `<!DOCTYPE html><html><head></head><body><pre>${redirect('/guides/x')}</pre></body></html>`
  assert.equal(withBase(page, base), page)
})

test('fixRedirects corrects the redirect pages of a folder', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'docs-redirects-'))
  mkdirSync(join(dir, 'de-DE/guides'), { recursive: true })
  const file = join(dir, 'de-DE/guides/index.html')
  writeFileSync(file, redirect('/de-DE/guides/x'))
  await fixRedirects(dir, base)
  assert.equal(readFileSync(file, 'utf8'), redirect('/__ss_base__/de-DE/guides/x'))
})

for (const prefix of ['', '/docs']) {
  test(`English aliases and root links below ${prefix}/`, async () => {
    const dir = mkdtempSync(join(tmpdir(), 'docs-aliases-'))
    for (const locale of ['', 'de-DE/']) {
      const target = `${prefix}/${locale}guide/start/`
      mkdirSync(join(dir, locale, 'guide/start'), { recursive: true })
      writeFileSync(join(dir, locale, 'index.html'), `<meta http-equiv="refresh" content="0; url=${target}">`)
      writeFileSync(join(dir, locale, 'guide/start/index.html'), `<html lang="${locale ? 'de-DE' : 'en-US'}">`)
    }
    await fixRedirects(dir, prefix + '/')
    const check = (route: string, target: string) => {
      const html = readFileSync(join(dir, route, 'index.html'), 'utf8')
      assert.ok(html.includes(`content="0; url=${prefix}/${target}"`))
      assert.ok(html.includes(`href="${prefix}/${target}"`))
    }
    check('', 'guide/start/')
    check('de-DE', 'de-DE/guide/start/')
    check('en-US', '')
    check('en-US/guide/start', 'guide/start/')
    assert.deepEqual(readdirSync(join(dir, 'en-US')).sort(), ['guide', 'index.html'])
  })
}
