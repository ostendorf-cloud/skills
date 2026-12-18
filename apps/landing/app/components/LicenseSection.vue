<!-- SPDX-License-Identifier: Apache-2.0 -->
<script setup lang="ts">
import { Code, FileText } from '@lucide/vue'

// The license of the skills and of this site.
const { t } = useI18n()
const links = useSiteLinks()
</script>

<template>
  <section aria-labelledby="license" class="border-t px-4 py-20 sm:px-6 sm:py-28">
    <div class="mx-auto max-w-6xl">
      <SectionHeading
        id="license"
        align="start"
        :eyebrow="t('licence.eyebrow')"
        :icon="FileText"
        :title="t('licence.title')"
        :intro="t('licence.text')"
      />
      <div class="mt-8 flex flex-wrap gap-3">
        <div v-if="links.repository" :data-ss-any="links.repository">
          <UiButton as-child variant="outline">
            <a :href="links.repository"><Code aria-hidden="true" />{{ t('licence.sourceLink') }}</a>
          </UiButton>
        </div>
        <div v-if="links.license" :data-ss-any="links.license">
          <UiButton as-child variant="outline">
            <a :href="links.license">{{ t('licence.licenceLink') }}</a>
          </UiButton>
        </div>
      </div>
    </div>
  </section>
</template>
