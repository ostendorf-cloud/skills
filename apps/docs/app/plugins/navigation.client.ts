// SPDX-License-Identifier: Apache-2.0

// duxt 0.29.0 updates the source of its navigation tree in an effect, but Nuxt fetches as soon as
// the key changes, so the tree of the new language can hold the titles of the previous one. Refresh
// the navigation trees after the effect. The keys start with the prefix that useDuxtNavigation of the
// layer sets, and _asyncData is internal to Nuxt: check both after an update.
export default defineNuxtPlugin((app) => {
  app.hook('i18n:localeSwitched', async () => {
    if (app.isHydrating) return
    await nextTick()
    const keys = Object.keys(app._asyncData).filter((key) => key.startsWith('duxt-navigation-'))
    if (keys.length) await app.runWithContext(() => refreshNuxtData(keys))
  })
})
