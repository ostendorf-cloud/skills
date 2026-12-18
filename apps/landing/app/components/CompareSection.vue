<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { ArrowRight, Scale } from '@lucide/vue'
import comparison from '../../content/comparison.json'

// The short comparison: the rows of comparison.json that are marked for this page. The full table
// with its sources is a page of the documentation and holds the same cells. From a medium screen
// on it is a table. Below that every row is a card, so no column is squeezed.
const { t, locale } = useI18n()
const links = useSiteLinks()

type Cell = Record<string, string>
const tools = computed(() =>
  comparison.tools.map((tool) => ({
    id: tool.id,
    name: (tool.name as Cell)[locale.value] ?? '',
  })),
)
const rows = computed(() =>
  comparison.rows
    .filter((row) => row.landing)
    .map((row) => ({
      id: row.id,
      label: (row.label as Cell)[locale.value] ?? '',
      cells: comparison.tools.map((tool) => ({
        tool: tool.id,
        text: ((row.cells as Record<string, Cell>)[tool.id] ?? {})[locale.value] ?? '',
      })),
    })),
)
const checked = computed(() =>
  new Intl.DateTimeFormat(locale.value, { dateStyle: 'long', timeZone: 'UTC' }).format(
    new Date(comparison.checked),
  ),
)
</script>

<template>
  <section aria-labelledby="compare" class="band bg-muted/30 px-4 py-20 sm:px-6 sm:py-28">
    <SectionHeading
      id="compare"
      :eyebrow="t('compare.eyebrow')"
      :icon="Scale"
      :title="t('compare.title')"
      :intro="t('compare.intro')"
    />

    <div class="mx-auto mt-14 hidden max-w-6xl overflow-hidden rounded-xl border bg-card md:block">
      <UiTable class="table-fixed">
        <UiTableCaption class="sr-only">{{ t('compare.caption') }}</UiTableCaption>
        <UiTableHeader>
          <UiTableRow>
            <UiTableHead class="w-[14%]"><span class="sr-only">{{ t('compare.aspect') }}</span></UiTableHead>
            <UiTableHead
              v-for="tool in tools"
              :key="tool.id"
              class="px-4 py-3 align-bottom font-semibold whitespace-normal text-foreground"
              :class="tool.id === 'skills' ? 'compare-own' : ''"
            >
              {{ tool.name }}
            </UiTableHead>
          </UiTableRow>
        </UiTableHeader>
        <UiTableBody>
          <UiTableRow v-for="row in rows" :key="row.id">
            <UiTableHead scope="row" class="px-4 py-3 align-top font-medium whitespace-normal text-muted-foreground">
              {{ row.label }}
            </UiTableHead>
            <UiTableCell
              v-for="cell in row.cells"
              :key="cell.tool"
              class="px-4 py-3 align-top whitespace-normal"
              :class="cell.tool === 'skills' ? 'compare-own' : ''"
            >
              <CompareCell :text="cell.text" />
            </UiTableCell>
          </UiTableRow>
        </UiTableBody>
      </UiTable>
    </div>

    <ul class="mx-auto mt-12 flex max-w-xl flex-col gap-4 md:hidden">
      <li v-for="row in rows" :key="row.id" class="rounded-xl border bg-card p-4">
        <h3 class="text-sm font-semibold text-muted-foreground">{{ row.label }}</h3>
        <dl class="mt-3 flex flex-col gap-3">
          <div
            v-for="cell in row.cells"
            :key="cell.tool"
            class="rounded-lg px-3 py-2"
            :class="cell.tool === 'skills' ? 'compare-own' : ''"
          >
            <dt class="text-sm font-semibold">{{ tools.find((tool) => tool.id === cell.tool)?.name }}</dt>
            <dd class="mt-0.5 text-sm text-muted-foreground"><CompareCell :text="cell.text" /></dd>
          </div>
        </dl>
      </li>
    </ul>

    <div class="mx-auto mt-8 flex max-w-6xl flex-col items-center gap-4 text-center">
      <p class="text-sm text-muted-foreground">{{ t('compare.checked', { date: checked }) }}</p>
      <div v-if="links.compare" :data-ss-any="links.compare">
        <UiButton as-child variant="outline">
          <a :href="links.compare">{{ t('compare.link') }}<ArrowRight aria-hidden="true" /></a>
        </UiButton>
      </div>
    </div>

    <div class="mx-auto mt-16 max-w-2xl">
      <h3 class="text-xl font-semibold tracking-tight">{{ t('compare.notTitle') }}</h3>
      <ul class="mt-4 flex list-disc flex-col gap-2 pl-5 text-muted-foreground">
        <li>{{ t('compare.not1') }}</li>
        <li>{{ t('compare.not2') }}</li>
        <li>{{ t('compare.not3') }}</li>
      </ul>
    </div>
  </section>
</template>
