// SPDX-License-Identifier: Apache-2.0

// Puts the base path in front of the targets of the redirect pages. The layer writes such a page
// for every folder without a page of its own, and leaves the base path out, so below a path the
// page leads out of the site. It names its target twice: in a script and in a meta refresh.
import { readdir, readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

// The whole file, so a code sample in a page of the documentation never matches.
const redirectPage =
  /^(<!DOCTYPE html><html><head><script>location\.replace\(")(\/[^"]*)("\+location\.search\+location\.hash\)<\/script><meta http-equiv="refresh" content="0; url=)(\/[^"]*)("><\/head><\/html>)\s*$/

/** The page with the base path in front of both targets. Any other page stays as it is. */
export function withBase(html: string, baseURL: string): string {
  const base = baseURL.replace(/\/+$/, '')
  const add = (target: string) =>
    target === base || target.startsWith(`${base}/`) ? target : `${base}${target}`
  return html.replace(
    redirectPage,
    (_page, start: string, script: string, middle: string, refresh: string, end: string) =>
      `${start}${add(script)}${middle}${add(refresh)}${end}`,
  )
}

/** Corrects the redirect pages in a folder of static files. */
export async function fixRedirects(publicDir: string, baseURL: string): Promise<void> {
  for (const name of await readdir(publicDir, { recursive: true })) {
    if (!name.endsWith('index.html')) continue
    const path = join(publicDir, name)
    const text = await readFile(path, 'utf8')
    const fixed = withBase(text, baseURL)
    if (fixed !== text) await writeFile(path, fixed)
  }
}
