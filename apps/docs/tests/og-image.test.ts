// SPDX-License-Identifier: Apache-2.0

import { loadNuxtConfig } from '@nuxt/kit'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'

// The preview pictures render during the build, which shares the CPU with the other checks.
test('a preview picture has 120 s to render', async () => {
  const config = await loadNuxtConfig({ cwd: fileURLToPath(new URL('..', import.meta.url)) })
  const { ogImage } = config as { ogImage?: { security?: { renderTimeout?: number } } }
  assert.equal(ogImage?.security?.renderTimeout, 120_000)
})
