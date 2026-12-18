// SPDX-License-Identifier: Apache-2.0

import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8')

type Cell = Record<string, string>
const data = JSON.parse(read('../content/comparison.json')) as {
  checked: string
  tools: { id: string; name: Cell; sources: string[] }[]
  rows: { id: string; landing: boolean; label: Cell; cells: Record<string, Cell> }[]
}

const pages = [
  { locale: 'en-US', path: '../../../docs/01.getting-started/3.compare.md' },
  { locale: 'de-DE', path: '../../../docs/de/01.getting-started/3.compare.md' },
]

describe('the comparison data', () => {
  it('has a cell in every language for every tool of every row', () => {
    for (const row of data.rows) {
      for (const locale of ['en-US', 'de-DE']) {
        expect(row.label[locale], `${row.id} label ${locale}`).toBeTruthy()
        for (const tool of data.tools) {
          expect(row.cells[tool.id]?.[locale], `${row.id} ${tool.id} ${locale}`).toBeTruthy()
        }
      }
    }
  })

  it('names a source address for every tool, and the docs page lists it', () => {
    for (const tool of data.tools) {
      expect(tool.sources.length).toBeGreaterThan(0)
      for (const page of pages) {
        for (const source of tool.sources) {
          if (source.startsWith('https://github.com/ostendorf-cloud/skills/blob')) continue
          expect(read(page.path), `${tool.id} ${source}`).toContain(source)
        }
      }
    }
  })

  it('has a short version on the landing page that is a part of the full one', () => {
    const landing = data.rows.filter((row) => row.landing)
    expect(landing.length).toBeGreaterThan(0)
    expect(landing.length).toBeLessThan(data.rows.length)
  })
})

describe('the comparison page of the documentation', () => {
  for (const page of pages) {
    const text = read(page.path)
    const tableRows = text
      .split('\n')
      .filter((line) => line.startsWith('| '))
      .map((line) => line.slice(2, -2).split(' | '))

    it(`has the table of the data, row by row, in ${page.locale}`, () => {
      const [header, ...body] = tableRows
      expect(header?.slice(1)).toEqual(data.tools.map((tool) => tool.name[page.locale]))
      expect(body.map((cells) => cells.slice(1))).toEqual(
        data.rows.map((row) => data.tools.map((tool) => row.cells[tool.id]?.[page.locale])),
      )
      expect(body.map((cells) => cells[0])).toEqual(data.rows.map((row) => row.label[page.locale]))
    })

    it(`names the date of the check in ${page.locale}`, () => {
      const [year, month, day] = data.checked.split('-')
      const written = page.locale === 'en-US' ? data.checked : `${day}.${month}.${year}`
      expect(text).toContain(written)
    })
  }
})
