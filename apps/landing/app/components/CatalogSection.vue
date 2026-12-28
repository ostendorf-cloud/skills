<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { Library } from '@lucide/vue'
import catalog from '../../content/catalog.json'

// The groups, their counts and their skills come from the repository: `task catalog` writes
// the file, and `task check:catalog` fails when it is out of date. A card stays without a link
// when the address of the documentation is not set: the file server removes the link only.
const { t } = useI18n()
const links = useSiteLinks()
const groups = computed(() =>
  catalog.groups.map((group) => {
    const address = links.value.group(group.name)
    return { ...group, addresses: address ? [address] : [] }
  }),
)
</script>

<template>
  <section aria-labelledby="catalog" class="band px-4 py-20 sm:px-6 sm:py-28">
    <SectionHeading
      id="catalog"
      :eyebrow="t('catalog.eyebrow')"
      :icon="Library"
      :title="t('catalog.title')"
      :intro="t('catalog.intro', catalog.groups.length)"
    />
    <ul class="mx-auto mt-14 grid max-w-6xl gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li
        v-for="group in groups"
        :key="group.name"
        class="relative flex flex-col gap-3 rounded-xl border bg-card p-5 text-card-foreground transition-colors focus-within:ring-[3px] focus-within:ring-ring/50 hover:bg-accent"
      >
        <div class="flex items-baseline justify-between gap-3">
          <h3 class="font-mono text-lg font-semibold">{{ group.name }}</h3>
          <span class="text-sm text-muted-foreground tabular-nums">{{ t('catalog.count', group.count) }}</span>
        </div>
        <p class="flex flex-wrap gap-x-3 gap-y-1 font-mono text-xs text-muted-foreground">
          <span v-for="skill in group.skills" :key="skill">{{ skill }}</span>
        </p>
        <a
          v-for="address in group.addresses"
          :key="address"
          :href="address"
          :data-ss-any="address"
          :aria-label="t('catalog.groupLink', { name: group.name })"
          class="absolute inset-0 rounded-xl outline-none"
        />
      </li>
    </ul>
  </section>
</template>
