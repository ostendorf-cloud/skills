// SPDX-License-Identifier: Apache-2.0

import { buildHead } from '../../shared/seo'
import { ogHeight, ogPath, ogWidth } from '../../shared/og'

// The head of the imprint and the privacy page. Both are indexed and in the sitemap.
export function useLegalHead(path: '/imprint' | '/privacy', text: () => { title: string; description: string }) {
  const { t, locale } = useI18n()
  const settings = useSiteSettings()

  useHead(() =>
    buildHead({
      settings,
      locale: locale.value,
      path,
      title: `skills: ${text().title}`,
      description: text().description,
      image: {
        url: `${settings.siteUrl}${ogPath(locale.value)}`,
        width: ogWidth,
        height: ogHeight,
        alt: t('meta.imageAlt'),
      },
    }),
  )
}
