---
name: seo
description: "Rules for search engine optimisation of a Nuxt site: indexable and private pages, meta data, canonical and language links, sitemap, structured data, the site address. Use when adding a page or changing the head of a site."
paths: "**/nuxt.config.ts, **/app/pages/**"
license: Apache-2.0
---

# seo

## Pages

- A public site is prerendered and indexable.
- An app behind a sign-in is `noindex` (meta tag and `X-Robots-Tag`), disallowed in `robots.txt`, in no sitemap.
- An indexable page has one `h1`, a unique title and description from its content.
- The canonical link is absolute and self-referencing.
- Every locale has an absolute alternate link, the page's own included, plus `x-default`.
- Open Graph and Twitter card data with an image of 1200x630 from the own origin.
- Images have `width`, `height` and `alt`.
- A moved page keeps its address through a permanent redirect.
- Content of an indexable page is in the prerendered HTML.

## Modules

- `nuxt-site-config`, `@nuxtjs/robots`, `@nuxtjs/sitemap`, `nuxt-seo-utils`, `nuxt-schema-org`, `nuxt-og-image`, `nuxt-link-checker`, pinned exactly.
- Not the `@nuxtjs/seo` bundle.
- A site on the `duxt` layer inherits them. Add none.
- One sitemap index, a sitemap per locale, linked from `robots.txt`.
- OG fonts: the bundled font or repository files, `google: false`.

## Site address

- `site.url` is read once, from the setting of `i18n.baseUrl`.
- Canonical and alternate links, `og:image`, sitemap and `robots.txt` embed it at build time, not at container start.

## Structured data

- `Organization` or `SoftwareApplication` on the landing page, `BreadcrumbList` and `Article` on documentation.
- Only true values.
- JSON-LD needs no hash: `script-src` does not apply.

## Never

- Keyword stuffing, hidden text, a canonical to another site.
- `noindex` on a public page.
- Duplicate titles.
- An OG image from another origin.
- Tracking for SEO.

## Check

- The link checker passes at build.
- The sitemap lists exactly the indexable pages of every locale.
- Every indexable page has title, description, canonical and alternates.
- A pinned SEO audit, if the repository has one. Add none unasked.
