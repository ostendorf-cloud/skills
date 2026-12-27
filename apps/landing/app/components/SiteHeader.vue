<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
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

// Keep the list and its wrapper so Vue can hydrate the fragment left when the server
// removes an empty repository link.
const repository = computed(() => (links.value.repository ? [links.value.repository] : []))
</script>

<template>
  <CustomSiteHeader
    v-model="choice"
    :home-to="localePath('/')"
    :home-label="t('nav.home')"
    :docs-url="links.docs ?? undefined"
    :docs-label="t('nav.docs')"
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
    <template #controls>
      <div class="flex">
        <UiButton v-for="address in repository" :key="address" as-child variant="ghost" size="icon">
          <a :href="address" :aria-label="t('nav.repository')" :title="t('nav.repository')"><GithubMark /></a>
        </UiButton>
      </div>
    </template>
  </CustomSiteHeader>
</template>
