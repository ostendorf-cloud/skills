// SPDX-License-Identifier: Apache-2.0

export default defineNuxtPlugin({
  hooks: {
    'vue:setup'() {
      const { locale } = useI18n()
      const navigation = useDuxtNavigation()

      // Nuxt fetches synchronously when the key changes. On a cache miss the
      // handler can still read the previous language. Refresh the shared tree
      // after duxt's watchEffect has updated its source for the new locale.
      watch(locale, () => navigation.refresh(), { flush: 'post' })
    },
  },
})
