// SPDX-License-Identifier: Apache-2.0

// Puts the base path in front of the targets of the redirect pages. The layer writes such a page
// for every folder without a page of its own, and leaves the base path out, so below a path the
// page leads out of the site. It names its target twice: in a script and in a meta refresh.
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises'
import { dirname, join } from 'node:path'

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

// Nitro emits only a refresh for navigateTo. Keep a usable link when refreshes are disabled.
function redirect(target: string): string {
  return `<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=${target}"></head><body><a href="${target}">${target}</a></body></html>`
}

/** Correct redirects and mirror English routes as redirects after indexing has finished. */
export async function fixRedirects(publicDir: string, baseURL: string): Promise<void> {
  const base = baseURL.replace(/\/+$/, '')
  for (const name of await readdir(publicDir, { recursive: true })) {
    if (!/(^|\/)index\.html$/.test(name) || name.startsWith('en-US/')) continue
    const path = join(publicDir, name)
    const text = await readFile(path, 'utf8')
    let fixed = withBase(text, baseURL)
    const root = name === 'index.html' || name === 'de-DE/index.html'
    if (root) {
      const target = text.match(/<meta http-equiv="refresh" content="0; url=([^"]+)"/)?.[1]
      if (!target) throw new Error(`Missing refresh in ${name}`)
      fixed = redirect(target)
    }
    if (fixed !== text) await writeFile(path, fixed)

    if (name.startsWith('de-DE/')) continue
    if (!root && !redirectPage.test(text) && !/<html\s+lang="en-US"/.test(text)) continue
    const alias = join(publicDir, 'en-US', name)
    await mkdir(dirname(alias), { recursive: true })
    await writeFile(alias, redirect(`${base}/${name.slice(0, -'index.html'.length)}`))
  }
}
