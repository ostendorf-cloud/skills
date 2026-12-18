---
name: readme
description: "How a README is built: centered head with wordmark, one badge row and links, emoji before every heading, and what it holds. Use when creating or changing a README.md."
paths: "**/README.md"
license: Apache-2.0
---

# readme

This skill is the one place that allows emojis in repository text: in `##` headings of a README only.

## Head

- Order: a centered `<div align="center">` block, then `---`.
- Inside: the wordmark, one bold sentence saying what it is, the badge row, the links line.
- Wordmark: `<h1>` with `<picture>`, `<source media="(prefers-color-scheme: dark)">` and an `<img>` with `alt` (the name) and `height="48"`.
- Wordmark files `.github/assets/wordmark.svg` and `wordmark-dark.svg`, made with `scripts/wordmark.py`: plain SVG, one accent color.
- Links line: `**[📚 Documentation](url)**` first, then `·` and further links.

## Badges

- One line. Order: release, license, CI, Scorecard.
- Every badge is `[![label](image)](target)`. Query: `style=flat-square&labelColor=24292f&color=00656e`.
- Release: `https://img.shields.io/github/v/release/<owner>/<repo>`, target `.../releases/latest`. Add it with the first release.
- License: `https://img.shields.io/badge/license-<SPDX, - written --, - between words _>-00656e`, target `LICENSE`.
- CI: `https://img.shields.io/github/actions/workflow/status/<owner>/<repo>/check.yaml?label=CI`, without `color`. Target the workflow page.
- Scorecard: `https://img.shields.io/ossf-scorecard/github.com/<owner>/<repo>?label=scorecard`, target `https://scorecard.dev/viewer/?uri=github.com/<owner>/<repo>`. Only with a scorecard workflow.
- A private repository has no badges. Its head is the wordmark, the sentence and the links line.

## Headings

- Every `##` starts with one emoji: ✨ What it is or features, 🚧 Status, 📦 Install, 🚀 Quick start, 📚 Documentation, 🛠️ Development, 🤝 Contributing, 🔒 Security, 📄 License.
- Another section takes one fitting emoji, the same in every repository.

## Body

- What it is, status, a quick start of at most ten lines, a link to the documentation.
- Installation details, configuration tables, guides and reference live in the documentation.

## Never

- A badge without a target, or an image that does not load.
- More than one line of badges.
- An emoji in a sentence or in a `#` or `###` heading.
- HTML beyond the head.
- A hand-drawn wordmark.

## Check

- The README renders on github.com in light and dark.
