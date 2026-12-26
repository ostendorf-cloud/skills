<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { BookOpenText } from '@lucide/vue'

// The header of the UI library: the name on the left, on the right the documentation as a text
// link, the language switch, the theme switch and the repository as an icon link.
const { t, locale, locales, setLocale } = useI18n()
const localePath = useLocalePath()
const links = useSiteLinks()

const languages = computed(() =>
  locales.value.map((item) => ({ code: item.code, name: item.name ?? item.code })),
)
const choice = computed({
  get: () => locale.value as string,
  set: (code: string) => void setLocale(code as typeof locale.value),
})
const languageLabel = computed(() =>
  t('preferences.languageCurrent', {
    name: languages.value.find((item) => item.code === locale.value)?.name ?? locale.value,
  }),
)

// A link is a list with no entry or one, not an element with v-if: the file server removes the
// element of an empty address, and Vue would expect a comment there. The element around each
// list stays for the same reason.
const docs = computed(() => (links.value.docs ? [links.value.docs] : []))
const repository = computed(() => (links.value.repository ? [links.value.repository] : []))
</script>

<template>
  <CustomSiteHeader
    v-model="choice"
    :home-to="localePath('/')"
    :home-label="t('nav.home')"
    :nav-label="t('nav.label')"
    :locales="languages"
    :language-label="languageLabel"
    :theme-label="t('preferences.theme')"
    :light-label="t('theme.light')"
    :dark-label="t('theme.dark')"
    :system-label="t('theme.system')"
  >
    <template #logo>
      <span class="flex items-center gap-2">
        <BrandMark />
        {{ t('app.name') }}
      </span>
    </template>
    <div class="flex flex-1 justify-end">
      <UiButton v-for="address in docs" :key="address" as-child variant="ghost" size="sm">
        <a :href="address"><BookOpenText aria-hidden="true" />{{ t('nav.docs') }}</a>
      </UiButton>
    </div>
    <template #controls>
      <div class="flex">
        <UiButton v-for="address in repository" :key="address" as-child variant="ghost" size="icon">
          <a :href="address" :aria-label="t('nav.repository')" :title="t('nav.repository')"><GithubMark /></a>
        </UiButton>
      </div>
    </template>
  </CustomSiteHeader>
</template>
