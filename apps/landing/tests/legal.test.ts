// SPDX-License-Identifier: Apache-2.0

import { describe, expect, it } from 'vitest'
import { storageParagraphs } from '../app/legal/storage'
import { installStorageKey } from '../shared/install'

// The keys a text names are in the quotation marks of its language.
const keys = (paragraphs: string[], quoted: RegExp) =>
  paragraphs.flatMap((text) => [...text.matchAll(quoted)].map((match) => match[1]))

describe('the own text of the privacy page', () => {
  const english = keys(storageParagraphs['en-US'], /"([^"]+)"/g)
  const german = keys(storageParagraphs['de-DE'], /„([^“]+)“/g)

  it('has the same number of paragraphs in both languages', () => {
    expect(storageParagraphs['de-DE']).toHaveLength(storageParagraphs['en-US'].length)
  })

  it('names the same keys in both languages', () => {
    expect(german).toEqual(english)
  })

  it('names the key of the chosen way to install', () => {
    expect(english).toContain(installStorageKey)
  })
})
