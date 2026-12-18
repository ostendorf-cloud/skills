<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { ArrowRight, FileText } from '@lucide/vue'
import catalogue from '../../content/catalogue.json'
import skill from '../../content/example-skill.md?raw'

// The skill is the file of the repository, copied by `task catalogue` and checked by
// `task check:catalogue`. The commands are the first way to install of the documentation.
const { t } = useI18n()
const links = useSiteLinks()
const install =
  'claude plugin marketplace add ostendorf-cloud/skills\n' +
  'claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills'
</script>

<template>
  <section aria-labelledby="example" class="border-t bg-muted/40 px-4 py-20 sm:px-6 sm:py-28">
    <div class="mx-auto grid max-w-6xl items-start gap-12 lg:grid-cols-2 lg:gap-16">
      <div class="flex flex-col gap-8">
        <SectionHeading
          id="example"
          align="start"
          :eyebrow="t('example.eyebrow')"
          :icon="FileText"
          :title="t('example.title')"
          :intro="t('example.intro')"
        />
        <WindowFrame :title="t('example.installTitle')">
          <pre
            class="p-4 font-mono text-sm leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere] sm:p-6"
            tabindex="0"
            :aria-label="t('example.installTitle')"
          >{{ install }}</pre>
        </WindowFrame>
        <div v-if="links.write" :data-ss-any="links.write">
          <UiButton as-child variant="outline">
            <a :href="links.write">{{ t('example.link') }}<ArrowRight aria-hidden="true" /></a>
          </UiButton>
        </div>
      </div>
      <WindowFrame :title="catalogue.example">
        <pre
          class="p-4 font-mono text-xs leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere] sm:p-6 sm:text-sm"
          tabindex="0"
          :aria-label="t('example.windowTitle')"
        >{{ skill }}</pre>
      </WindowFrame>
    </div>
  </section>
</template>
