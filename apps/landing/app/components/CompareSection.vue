<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { ArrowRight, Scale } from '@lucide/vue'

// Two sentences and a link: the comparison itself is a page of the documentation, where every
// cell has a source. The link is built from the address of the documentation, which is a setting
// of the running site. Below it, three cases in which the collection is the wrong choice.
const { t } = useI18n()
const links = useSiteLinks()
// The fragment stays in the HTML when the server removes the documentation link.
const compare = computed(() => (links.value.compare ? [links.value.compare] : []))
</script>

<template>
  <section aria-labelledby="compare" class="band bg-muted/30 px-4 py-20 sm:px-6 sm:py-28">
    <div class="mx-auto max-w-2xl">
      <SectionHeading
        id="compare"
        align="start"
        :eyebrow="t('compare.eyebrow')"
        :icon="Scale"
        :title="t('compare.title')"
        :intro="t('compare.intro')"
      />
      <div v-for="address in compare" :key="address" :data-ss-any="address" class="mt-6">
        <UiButton as-child variant="outline">
          <a :href="address">{{ t('compare.link') }}<ArrowRight aria-hidden="true" /></a>
        </UiButton>
      </div>

      <h3 class="mt-14 text-xl font-semibold tracking-tight">{{ t('compare.notTitle') }}</h3>
      <ul class="mt-4 flex list-disc flex-col gap-2 pl-5 text-muted-foreground">
        <li>{{ t('compare.not1') }}</li>
        <li>{{ t('compare.not2') }}</li>
        <li>{{ t('compare.not3') }}</li>
      </ul>
    </div>
  </section>
</template>
