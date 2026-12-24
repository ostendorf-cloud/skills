---
name: seo
description: "Rules for search engine optimization of a Nuxt site: indexable and private pages, meta data, canonical and language links, sitemap, structured data, the site address. Use when adding a page or changing the head of a site."
paths: "**/nuxt.config.ts, **/app/pages/**"
license: Apache-2.0
---

# seo

## Pages

- A public site is indexable, with its content in the prerendered HTML.
- An app behind a sign-in is `noindex` (meta tag and `X-Robots-Tag`), in no sitemap.
- `robots.txt` disallows no `noindex` page, else no crawler reads it.
- The root page only leads to a language: `noindex, follow`, in no sitemap, a plain link per language.
- An indexable page has one `h1`, a unique title and description from its content.
- The canonical link is absolute and self-referencing.
- Every locale has an absolute alternate link, the page's own included, plus `x-default`.
- Open Graph and Twitter card data with an image of 1200x630 from the own origin.
- Images have `width`, `height` and `alt`.
- A moved page keeps its address through a permanent redirect.

## Implementation

- A site on the `duxt` layer inherits its SEO modules. OG fonts: the bundled font or repository files, `google: false`.
- Any other site writes head, sitemaps, `robots.txt` and structured data in own code, without SEO modules. The preview picture is a committed file.
- Its page addresses end in `/`, else the file server redirects.
- One sitemap index, a sitemap per locale, linked from `robots.txt`.

## Site address

- One setting, also used for `i18n.baseUrl`.
- The build writes it as a placeholder, filled at container start (skill `container-images`).

## Structured data

- `Organization` or `SoftwareApplication` on the landing page, `BreadcrumbList` and `Article` on documentation.
- Only true values.
- JSON-LD needs no hash: `script-src` does not apply.

## Never

- Keyword stuffing, hidden text, a canonical to another site.
- `noindex` on a public page, except the root.

## Check

- A check reads the built files: `references/built-files.md`.
- A pinned SEO audit, if the repository has one. Add none unasked.
