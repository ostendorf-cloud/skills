// SPDX-License-Identifier: Apache-2.0

// Everything the theme shows is data. The pages come from the docs folder at the root of the
// repository, German pages from docs/de. The files of the logo are set in nuxt.config.ts, because
// their address carries the base path of the site.
export default defineAppConfig({
  duxt: {
    title: 'skills',
    organization: { name: 'skills' },
    logo: { alt: 'skills' },
    locales: ['en-US', 'de-DE'],
    sourceOptions: { defaultLocale: 'en-US' },
    sources: [
      {
        path: 'docs',
        locales: ['en-US', { locale: 'de-DE', path: 'docs/de' }],
        // The build reads no git history, so a build in a container and one in a checkout agree.
        history: false,
      },
    ],
    sections: [
      {
        label: { 'en-US': 'Getting started', 'de-DE': 'Erste Schritte' },
        to: '/getting-started',
        icon: 'lucide:rocket',
      },
      { label: { 'en-US': 'Guides', 'de-DE': 'Anleitungen' }, to: '/guides', icon: 'lucide:book-open' },
      { label: { 'en-US': 'Catalog', 'de-DE': 'Katalog' }, to: '/catalogue', icon: 'lucide:library' }, // spelling-ok: URL path of the pages
    ],
    navigation: [
      {
        label: { 'en-US': 'Docs', 'de-DE': 'Doku' },
        to: '/getting-started',
        icon: 'lucide:book-open-text',
      },
    ],
    // No tracking: the page feedback row needs a collector, so it is off.
    feedback: false,
  },
})
