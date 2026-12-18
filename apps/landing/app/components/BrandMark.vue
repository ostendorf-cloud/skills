<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
// The mark of the product: one sheet with a folded corner and a check. A skill is a short file of
// rules, and the check says the agent follows them. The same drawing as the icon of the site.
withDefaults(defineProps<{ small?: boolean }>(), { small: false })
</script>

<template>
  <svg
    viewBox="0 0 32 32"
    class="shrink-0 text-primary"
    :class="small ? 'size-4' : 'size-6'"
    fill="none"
    stroke="currentColor"
    stroke-width="2.4"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <path d="M9 4h10l6 6v16a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" />
    <path d="M19 4v6h6" />
    <path d="M11.5 19l3 3 6-6.5" />
  </svg>
</template>
