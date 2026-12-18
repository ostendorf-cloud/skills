// SPDX-License-Identifier: Apache-2.0

import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8')

// The page shows a skill and the groups of the repository. Neither is typed for the page: `task
// catalogue` writes the files, and `task check:catalogue` fails when they are out of date. These
// tests check that the files agree with the repository.
describe('the content of the page', () => {
  const data = JSON.parse(read('../content/catalogue.json')) as {
    skills: number
    groups: { name: string; count: number; skills: string[] }[]
    example: string
  }

  it('shows the file of a skill of the repository, unchanged', () => {
    expect(read('../content/example-skill.md')).toBe(read(`../../../${data.example}`))
  })

  it('counts the skills of each group and in total', () => {
    expect(data.groups.every((group) => group.count === group.skills.length)).toBe(true)
    expect(data.groups.reduce((sum, group) => sum + group.count, 0)).toBe(data.skills)
  })

  it('has the skills of the plugin manifest', () => {
    const manifest = JSON.parse(read('../../../.claude-plugin/plugin.json')) as { skills: string[] }
    expect(data.skills).toBe(manifest.skills.length)
  })
})
