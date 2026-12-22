// SPDX-License-Identifier: Apache-2.0

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

// The comparison page exists in both languages. The words differ, the facts must not: the same
// rows in the same groups, the same mark in every cell, the same sources and the same sections.
const read = (path: string) => readFileSync(new URL(`../../../docs/${path}`, import.meta.url), 'utf8')
const pages = { en: read('01.getting-started/3.compare.md'), de: read('de/01.getting-started/3.compare.md') }

const marks: Record<string, string> = {
  Yes: 'yes',
  Ja: 'yes',
  No: 'no',
  Nein: 'no',
  Partly: 'partly',
  Teilweise: 'partly',
  'Not documented': 'unknown',
  'Nicht dokumentiert': 'unknown',
  'Not applicable': 'n/a',
  'Nicht zutreffend': 'n/a',
}

function table(page: string) {
  const rows = page
    .split('\n')
    .filter((line) => line.startsWith('|'))
    .map((line) => line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim()))
  return rows.slice(2) // without the header and the separator
}

/** A group row has a bold name and empty cells. Any other row is a feature with a mark in each tool cell. */
function shape(page: string): string[] {
  return table(page).map((cells) => {
    if (cells.slice(1).every((cell) => cell === '')) return 'group'
    return cells
      .slice(1)
      .map((cell) => {
        const mark = /^\*\*([^*]+)\*\*/.exec(cell)?.[1] ?? ''
        const kind = marks[mark]
        assert.ok(kind, `the cell "${cell}" does not start with a known mark`)
        return kind
      })
      .join(',')
  })
}

test('both languages have the same rows, groups and marks', () => {
  assert.deepEqual(shape(pages.de), shape(pages.en))
  assert.ok(shape(pages.en).length > 8)
})

test('both languages have the same tools in the same order', () => {
  const header = (page: string) => [...page.matchAll(/\]\((https:\/\/[^)]+)\)/g)].slice(0, 4).map((m) => m[1])
  assert.deepEqual(header(pages.de), header(pages.en))
  assert.equal(header(pages.en).length, 4)
})

test('both languages have the same sections and link the same addresses', () => {
  const sections = (page: string) => page.split('\n').filter((line) => line.startsWith('## ')).length
  assert.equal(sections(pages.de), sections(pages.en))
  const addresses = (page: string) => [...new Set([...page.matchAll(/https:\/\/[^\s)`]+/g)].map((m) => m[0]))].sort()
  assert.deepEqual(addresses(pages.de), addresses(pages.en))
})

test('both languages name the same date of the check', () => {
  assert.match(pages.en, /2026-12-22/)
  assert.match(pages.de, /22\.12\.2026/)
})
