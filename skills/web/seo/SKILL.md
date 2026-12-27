---
name: seo
description: "Search data for any site and SEO for Nuxt pages. Use for search performance analysis, keyword research or competitor research, and when adding a Nuxt page or changing the head of a Nuxt site."
license: Apache-2.0
---

# seo

- For search research, follow [Search data](references/search-data.md).

## Nuxt pages

- Make public content indexable in prerendered HTML.
- For sign-in apps, set `noindex` in both a meta tag and `X-Robots-Tag`.
- Exclude `noindex` pages from sitemaps.
- Allow crawlers to read `noindex` pages in `robots.txt`.
- Use the root only as a language selector with `noindex, follow` and plain links to each language.
- Give each indexable page one `h1`, a unique title and a unique description from its content.
- Use an absolute self-referencing canonical link.
- Include absolute alternate links for every locale including the current one and `x-default`.
- Supply Open Graph and Twitter card data with a same-origin 1200x630 image.
- Set image `width`, `height` and `alt`.
- Redirect moved pages permanently.

## Nuxt implementation

- On `duxt`, inherit its SEO modules.
- For `duxt` OG fonts, use the bundled font or repository files with `google: false`.
- On other Nuxt sites, implement head, sitemaps, `robots.txt` and structured data without SEO modules.
- Commit their preview image.
- End their page addresses with `/`.
- Link one sitemap index with a sitemap per locale from `robots.txt`.
- Share one site address setting with `i18n.baseUrl`.
- Build with a site address placeholder.
- Replace it at container start (skill `container-images`).
- Use `Organization` or `SoftwareApplication` on landing pages.
- Use `BreadcrumbList` and `Article` on documentation.
- Include only true values.
- Skip hashes for JSON-LD because `script-src` does not apply.

## Never

- Avoid keyword stuffing, hidden text and cross-site canonicals.
- Never mark public pages `noindex` except the language selector at the root.

## Check

- Verify Nuxt builds against [Built files](references/built-files.md).
- Run the Nuxt repository's pinned SEO audit if present.
- Add an audit only on request.
