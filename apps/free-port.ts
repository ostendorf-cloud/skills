// SPDX-License-Identifier: Apache-2.0

import { once } from 'node:events'
import { createServer, type AddressInfo } from 'node:net'

export async function freePort(exclude?: string): Promise<string> {
  const server = createServer().listen(0, '127.0.0.1')
  await once(server, 'listening')
  const { port } = server.address() as AddressInfo
  await once(server.close(), 'close')
  return String(port) === exclude ? freePort(exclude) : String(port)
}
