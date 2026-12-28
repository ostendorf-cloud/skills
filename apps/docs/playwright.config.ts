// SPDX-License-Identifier: Apache-2.0

import { defineConfig, devices } from '@playwright/test'
import { freePort } from '../free-port.ts'

// Workers read the config again. Keep both ports for the duration of the run.
process.env.DOCS_PORT_ROOT ||= await freePort()
process.env.DOCS_PORT_PATH ||= await freePort(process.env.DOCS_PORT_ROOT)
const sites = [
  { port: process.env.DOCS_PORT_ROOT, path: '/' },
  { port: process.env.DOCS_PORT_PATH, path: '/docs/' },
].map(({ port, path }) => ({ port, baseURL: `http://127.0.0.1:${port}${path}` }))

export default defineConfig({
  testDir: 'e2e',
  reporter: 'list',
  projects: sites.map(({ baseURL }) => ({
    name: new URL(baseURL).pathname,
    use: { ...devices['Desktop Chrome'], baseURL },
  })),
  webServer: sites.map(({ port, baseURL }) => ({
    command: 'static-server serve .output/public',
    url: baseURL,
    reuseExistingServer: false,
    env: {
      STATIC_SERVER_MANIFEST: '../../build/docs/static-server.yaml',
      STATIC_SERVER_LISTEN_ADDR: `127.0.0.1:${port}`,
      STATIC_SERVER_PUBLIC_URL: baseURL,
    },
  })),
})
