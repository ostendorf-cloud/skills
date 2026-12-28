// SPDX-License-Identifier: Apache-2.0

import { once } from 'node:events'
import { createServer, type AddressInfo } from 'node:net'
import { defineConfig, devices } from '@playwright/test'

// The suite runs against a file server that serves the build with the placeholders of the image,
// as the container does: `scripts/site_server.py` reads the settings of the base image
// (STATIC_SERVER_*) and writes the values into the files when it starts. `task check:landing-e2e`
// builds the site first.

// Another process can take the port before the server binds it. `scripts/landing_e2e.py` then
// runs the suite again.
async function freePort(exclude?: string): Promise<string> {
  const server = createServer().listen(0, '127.0.0.1')
  await once(server, 'listening')
  const { port } = server.address() as AddressInfo
  await once(server.close(), 'close')
  return String(port) === exclude ? freePort(exclude) : String(port)
}

// The workers load this config again and must get the same port, so it goes through the
// environment.
process.env.LANDING_E2E_PORT ||= await freePort()
const port = process.env.LANDING_E2E_PORT

process.env.LANDING_NO_DOCS_PORT ||= await freePort(port)
const noDocsPort = process.env.LANDING_NO_DOCS_PORT
if (noDocsPort === port) throw new Error('The landing servers need distinct ports')

function webServer(port: string, docsUrl: string) {
  return {
    command: 'python ../../scripts/site_server.py',
    url: `http://127.0.0.1:${port}/en-US/`,
    reuseExistingServer: false,
    env: {
      STATIC_SERVER_DIR: '.output/public',
      STATIC_SERVER_MANIFEST: '../../build/landing/static-server.yaml',
      STATIC_SERVER_LISTEN_ADDR: `127.0.0.1:${port}`,
      STATIC_SERVER_PUBLIC_URL: `http://127.0.0.1:${port}`,
      STATIC_SERVER_VAR_DOCS_URL: docsUrl,
      STATIC_SERVER_VAR_REPOSITORY_URL: 'https://github.com/example/skills',
      STATIC_SERVER_VAR_IMPRINT_URL: 'https://example.com/imprint',
      // An invented operator, so that the legal pages show their text.
      STATIC_SERVER_VAR_OPERATOR_NAME: 'Erika Example',
      STATIC_SERVER_VAR_OPERATOR_STREET: 'Example Street 1',
      STATIC_SERVER_VAR_OPERATOR_POSTAL_CODE: '12345',
      STATIC_SERVER_VAR_OPERATOR_CITY: 'Example City',
      STATIC_SERVER_VAR_OPERATOR_EMAIL: 'mail@example.com',
      STATIC_SERVER_VAR_PRIVACY_SELF_HOSTING: 'true',
    },
  }
}

export default defineConfig({
  testDir: 'e2e',
  testMatch: '**/*.spec.ts',
  fullyParallel: true,
  retries: 0,
  reporter: [['list']],
  use: { baseURL: `http://127.0.0.1:${port}`, trace: 'off' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [webServer(port, 'https://docs.example.com'), webServer(noDocsPort, '')],
})
