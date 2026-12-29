<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import catalog from '../../content/catalog.json'
import { installMethods } from '../../shared/install'

// The headline, one line on what the collection is, and the ways to install it. The choice of the
// way is kept for the visit and for the next one: the example further down follows it.
const { t } = useI18n()
const links = useSiteLinks()
// The fragment stays in the HTML when the server removes the documentation link.
const install = computed(() => (links.value.install ? [links.value.install] : []))
const { method, choose } = useInstallMethod()
</script>

<template>
  <section class="hero-backdrop px-4 pt-14 pb-16 sm:px-6 sm:pt-24 sm:pb-24">
    <div class="mx-auto max-w-3xl text-center">
      <p class="mx-auto inline-flex items-center gap-2 rounded-full border bg-background/70 px-3 py-1 text-sm text-muted-foreground">
        <BrandMark small />
        {{ t('hero.badge', catalog.skills) }}
      </p>
      <h1 class="mt-6 text-4xl font-semibold tracking-tighter text-balance sm:text-6xl">{{ t('hero.title') }}</h1>
      <p class="mx-auto mt-6 max-w-2xl text-lg text-muted-foreground text-pretty sm:text-xl">
        {{ t('hero.lead', { count: catalog.skills }) }}
      </p>
      <p class="mx-auto mt-4 max-w-2xl text-pretty">
        <a href="https://my-skills.ostendorf.cloud/" class="underline underline-offset-4">{{ t('hero.ownerSkills') }}</a>
      </p>
    </div>

    <div class="install-panel mx-auto mt-10 max-w-2xl rounded-2xl border bg-card/90 p-3 text-left sm:p-4">
      <UiTabs :model-value="method" @update:model-value="choose">
        <UiTabsList :aria-label="t('install.label')" class="h-auto w-full flex-wrap justify-start gap-1 bg-transparent p-0">
          <UiTabsTrigger v-for="id in installMethods" :key="id" :value="id" class="flex-none px-2.5 py-1.5">
            {{ t(`install.${id}.tab`) }}
          </UiTabsTrigger>
        </UiTabsList>
        <UiTabsContent v-for="id in installMethods" :key="id" :value="id" class="mt-2 flex flex-col gap-3">
          <InstallSnippet :method="id" :title="t(`install.${id}.title`)" />
          <p class="px-1 text-sm text-muted-foreground">{{ t(`install.${id}.note`) }}</p>
        </UiTabsContent>
      </UiTabs>
    </div>

    <div class="mt-8 flex flex-wrap items-center justify-center gap-3">
      <UiButton v-for="address in install" :key="address" as-child size="lg">
        <a :href="address">{{ t('hero.start') }}<ArrowRight aria-hidden="true" /></a>
      </UiButton>
      <UiButton v-if="links.repository" as-child size="lg" variant="outline">
        <a :href="links.repository"><GithubMark />{{ t('hero.source') }}</a>
      </UiButton>
    </div>
  </section>
</template>
