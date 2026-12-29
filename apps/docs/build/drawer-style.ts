// SPDX-License-Identifier: Apache-2.0

// vaul-vue, the drawer of the duxt layer, adds a style element when its module loads. The policy of
// the image allows an inline style only when a page holds one with the same text, so every page holds
// a copy. Its media query never matches: the copy only provides the hash, and the element of vaul-vue
// styles the drawer.
// Remove this file, its test and the style in nuxt.config.ts when vaul-vue or the layer no longer adds
// the style from a script. The drawer test in e2e/navigation.spec.ts then passes without the copy.
import { readFileSync, realpathSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

// A text with an escape sequence does not match: the copy would differ from the style in the browser.
const styleText = /createTextNode\('([^'\\]*)'\)/

/** The text of the style element in the source of vaul-vue. */
export function styleOf(source: string): string {
  const text = styleText.exec(source)?.[1]
  if (!text) throw new Error('vaul-vue adds its style in a new way or not at all: update or remove build/drawer-style.ts')
  return text
}

/** The browser module of the installed vaul-vue. Only the layer depends on it, so it is resolved from there. */
export function drawerModule(): string {
  const layer = realpathSync(fileURLToPath(new URL('../node_modules/@kirchdev/duxt/package.json', import.meta.url)))
  return createRequire(layer).resolve('vaul-vue').replace(/index\.umd\.cjs$/, 'index.js')
}

/** The style that the installed vaul-vue adds in the browser. */
export function drawerStyle(): string {
  return styleOf(readFileSync(drawerModule(), 'utf8'))
}
