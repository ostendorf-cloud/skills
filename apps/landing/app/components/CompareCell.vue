<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
// A cell of the comparison. A part of the text in backticks is a command or a name of a file and
// shows as code. The text comes from content/comparison.json.
const props = defineProps<{ text: string }>()
const parts = computed(() =>
  props.text.split('`').map((value, index) => ({ value, code: index % 2 === 1 })),
)
</script>

<template>
  <span>
    <template v-for="(part, index) in parts" :key="index">
      <code v-if="part.code" class="rounded bg-muted px-1 py-0.5 font-mono text-[0.85em] [overflow-wrap:anywhere]">{{ part.value }}</code>
      <template v-else>{{ part.value }}</template>
    </template>
  </span>
</template>
