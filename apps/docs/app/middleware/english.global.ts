// SPDX-License-Identifier: Apache-2.0

// The catch-all route also accepts a default-language prefix on client navigation.
export default defineNuxtRouteMiddleware((to) => {
  if (/^\/en-US(?:\/|$)/.test(to.path)) {
    const path = to.path.replace(/^\/en-US\/*/, '/')
    return navigateTo({ path, query: to.query, hash: to.hash }, { replace: true, redirectCode: 301 })
  }
})
