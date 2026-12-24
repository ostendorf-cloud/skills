# Check of the built files

The check reads the build without a browser, as files or from a running file server, and fails on any finding. It expects the site address of what it reads: the placeholder in the files, the real address from the server. From a server, a listed address that redirects is a finding.

## Files

- `robots.txt` has `User-agent: *`, no `Disallow: /`, and names the sitemap index with its absolute address.
- The sitemap index lists one sitemap per locale. Each one exists and lists only pages of its locale.
- The sitemaps list every indexable page of every locale once, and nothing else. No page at all is a finding.
- A root page that only leads to a language has `noindex`.

## Each listed page

- `html lang` is the locale of the page.
- One `h1`. A title and a description that no other page has.
- One canonical link, equal to the address in the sitemap.
- Alternate links for every locale and `x-default`, absolute, equal to those in the sitemap.
- `og:title`, `og:description`, `og:url`, `og:image` and `twitter:card`. `og:url` equals the canonical link.
- The file of `og:image` is in the build and is 1200x630.

## Links

- Every internal link of every HTML file leads to a file of the build.
