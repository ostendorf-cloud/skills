# Workarounds in the browser

Rules for the app in `apps/docs`. They work around `duxt` 0.29.0. After an update of the layer or of Nuxt, test each one and drop it when the layer covers it.

## Language switch

After a switch of the language, the sidebar can keep the titles of the previous one. The layer changes the source of its tree in an effect, but Nuxt fetches as soon as the key changes. Refresh the tree after the effect, in `app/plugins/navigation.client.ts`:

```ts
export default defineNuxtPlugin((app) => {
  app.hook('i18n:localeSwitched', async () => {
    if (app.isHydrating) return
    await nextTick()
    const keys = Object.keys(app._asyncData).filter((key) => key.startsWith('duxt-navigation-'))
    if (keys.length) await app.runWithContext(() => refreshNuxtData(keys))
  })
})
```

- Never override a layout of the layer for this.
- `_asyncData` is internal to Nuxt.
- Test it in a browser on the built site: switch the language many times without a page load, also back to a page seen before, and compare the sidebar with the language each time. The fault shows only on some switches.

## Drawer style

`vaul-vue`, the drawer of the layer, adds a `<style>` element from its script. A policy that allows only the inline styles of the page by hash blocks it. Put a copy of the text into the page, so its hash is allowed. In `build/drawer-style.ts`:

```ts
import { readFileSync, realpathSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const styleText = /createTextNode\('([^'\\]*)'\)/

export function styleOf(source: string): string {
  const text = styleText.exec(source)?.[1]
  if (!text) throw new Error('vaul-vue adds its style in a new way or not at all: update or remove build/drawer-style.ts')
  return text
}

// Only the layer depends on vaul-vue, so it is resolved from there.
export function drawerStyle(): string {
  const layer = realpathSync(fileURLToPath(new URL('../node_modules/@kirchdev/duxt/package.json', import.meta.url)))
  const entry = createRequire(layer).resolve('vaul-vue').replace(/index\.umd\.cjs$/, 'index.js')
  return styleOf(readFileSync(entry, 'utf8'))
}
```

In `nuxt.config.ts`:

```ts
app: { head: { style: [{ innerHTML: drawerStyle(), media: 'not all' }] } },
```

- `media: 'not all'` keeps the copy without effect. The hash covers the text only.
- The build stops when the text is missing or holds an escape sequence, because the copy would then differ from the style in the browser.
- Never rewrite the code of `vaul-vue` in the build.
- Test `styleOf` with a matching source, one without a style and one with an escape sequence, and `drawerStyle` with the installed package.
- Test the served image in a browser: a page loads without a violation of the policy in the console.
