// SPDX-License-Identifier: Apache-2.0

import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { installCommands, installMethods, isInstallMethod } from '../shared/install'

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8')

/** The lines of every `sh` block of a page. */
function shellLines(page: string): Set<string> {
  const lines = new Set<string>()
  for (const block of page.matchAll(/```sh\n([\s\S]*?)```/g)) {
    for (const line of (block[1] ?? '').split('\n')) if (line.trim() !== '') lines.add(line.trim())
  }
  return lines
}

describe('the ways to install on the page', () => {
  for (const [name, path] of [
    ['English', '../../../docs/01.getting-started/2.install.md'],
    ['German', '../../../docs/de/01.getting-started/2.install.md'],
  ] as const) {
    const page = read(path)
    const documented = shellLines(page)

    it(`use only commands of the install page, in ${name}`, () => {
      for (const method of installMethods) {
        if (method === 'repository') continue
        for (const line of installCommands[method]) expect(documented, line).toContain(line)
      }
    })

    it(`add the project scope to both plugin commands as the page says, in ${name}`, () => {
      expect(page).toContain('--scope project')
      expect(installCommands.repository).toEqual(installCommands.plugin.map((line) => `${line} --scope project`))
    })
  }

  it('knows a method by its name only', () => {
    expect(isInstallMethod('plugin')).toBe(true)
    expect(isInstallMethod('brew')).toBe(false)
    expect(isInstallMethod(undefined)).toBe(false)
  })
})
