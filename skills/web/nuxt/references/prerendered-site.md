# Prerendered site

- `nuxt generate` writes every page as HTML. No server runs in production, only the file server.
- Do not set `ssr: false`.
- `server/routes/` holds only routes that the build writes into a file, such as `robots.txt`, the sitemaps and the root page. No API route.
- List each of them in `nitro.prerender.routes`, with every page no link leads to and `/404.html`. Set `nitro.prerender.failOnError: true`.
- One module reads and validates the settings of the build from the environment. Pages and routes get them through `runtimeConfig.public`. Nothing else holds an address.
- A setting that differs per deployment is built as a placeholder, which the file server fills at container start: skill `container-images`, `references/static-site.md`. No `config.json`.
- What the head, `robots.txt`, the sitemaps and the root page hold: skill `seo`.
