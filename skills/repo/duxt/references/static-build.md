# Static build of the docs app

Rules for the app in `apps/docs` and its image. They work around `duxt` 0.25.0. After an update of the layer, test each one and drop it when the layer covers it.

## Image

- The layer finds the repository root by a `.git` entry. When the build context has none, run `mkdir .git` in the build stage before `nuxt generate`. An empty folder is enough.
- Set `history: false` on every source in `app.config.ts`, so a build in a container and one in a checkout agree.
- Log and exit code of the build: skill `container-images`, `references/static-site.md`.

## Settings

- `duxt.feedback: false` in `app.config.ts`, unless the site has a collector for it.
- `icon.fallbackToApi: false` and `icon.provider: { server: 'server', client: 'none' }` in `nuxt.config.ts`. An icon that is not in the bundle then stays empty, so list each icon chosen at run time in `icon.clientBundle.icons`.

## robots.txt

- The robots module answers `/robots.txt` at run time only, and logs an error under a base path. Set `robots: { robotsTxt: false }`.
- Write the file in `server/routes/robots.txt.ts` and add `/robots.txt` to `nitro.prerender.routes`. It names `sitemap_index.xml` with the address in `i18n.baseUrl`.

## Base path

- Logo: the layer writes the address as it is. Set `duxt.logo.src` and `srcDark` in `nuxt.config.ts` with the base path in front.
- Head: the layer writes the `text/markdown` alternate and the `describedby` link without the base path. A plugin adds it in the head hook `tags:resolve`, on the server and in the browser, and skips an address that has it.
- Sitemap: the module adds the base path to `i18n.baseUrl`, which already has it. `static-server` folds the doubled placeholder. Another file server needs a fix in the build.
- `llms.txt`, `llms-full.txt` and `rss.xml` hold the origin without the base path. List them under `origin_with_base` in `static-server.yaml`.

## Redirects

- The layer writes a page with a meta refresh for each path in `redirectFrom` and for each folder without a page of its own. A folder page also has a second target in an inline script, `location.replace(...)`, which acts before the refresh. Both targets lack the base path, so below a path they lead nowhere.
- `redirectFrom` also gets such a page for every language of the layer, such as `fr-FR`, not only for those of the site.
- Keep `redirectFrom`. A local Nuxt module corrects the written files in the Nitro hook `compiled`: it puts the base path in front of each target that lacks it, in the refresh and in the script, and deletes the redirect pages of languages the site does not have.
- Test it in a build with `NUXT_APP_BASE_URL` set: every refresh and script target starts with the base path and its page exists in the output.

## Sitemap

A local Nuxt module corrects the written files in the Nitro hook `prerender:done`:

- `sitemap.xml` and `sitemap_index.xml` list only the languages of the site. The module lists every language of the layer.
- Every address has the alternate links of all languages its page exists in, plus `x-default`.
- The root address of each language is left out when it only redirects.

The same module deletes the folder `devtools` with the previews of the layer from the output, in the Nitro hook `compiled`. The layer copies it after the prerender.

## Legal links

- The layer reads `duxt.legal` once in a production build. A plugin sets it with `updateAppConfig` from the public runtime config before the first render, on the server and in the browser.
- Drop a value that is not an `http` or `https` address. No value means no link.
- Keep the address as written. A normalized one differs from the text the file server puts into the HTML.

## Start page

- When the product has its own landing page, `app/pages/index.vue` replaces the page of the layer and calls `navigateTo` with code 301 to the first page, in the language of the route.

## Root page

- With `i18n.strategy: 'prefix'` the layer has no page for `/`. Write one in `server/routes/index.html.ts` and add `/index.html` to `nitro.prerender.routes`. What it holds: skill `seo`.

## Checks

- Links: run `duxt report --json` after the build. Fail on every entry in `findings.errors` and `findings.warnings`, and when `pages` is missing or empty. The command exits with 1 on errors and still prints the report, so read the output in that case too.
- Languages: compare `docs/` with `docs/de/`. Both have the same files and complete front matter, and each pair of pages has the same number of headings and code blocks and the same internal links.
