---
name: readme
description: "How a README is built: centered head with wordmark, one badge row and links, emoji before every heading, and what it holds. Use when creating or changing a README.md."
paths: "**/README.md"
license: Apache-2.0
---

# readme

## Head

- Order: a centered `<div align="center">` block, then `---`.
- Inside: wordmark, one bold sentence, badge row, links line.
- Wordmark: `<h1>` with `<picture>`, `<source media="(prefers-color-scheme: dark)">` and an `<img>` with `alt` (the name) and `height="48"`.
- Files `.github/assets/wordmark.svg` and `wordmark-dark.svg`, made with `scripts/wordmark.py`.
- Links line: `**[📚 Documentation](url)**` first, then `·` and further links.

## Badges

- One line. Order: release, license, CI, Scorecard.
- Every badge is `[![label](image)](target)`. Query: `style=flat-square&labelColor=24292f&color=00656e`.
- Release: `https://img.shields.io/github/v/release/<owner>/<repo>`, target `.../releases/latest`. From the first release.
- License: `https://img.shields.io/badge/license-<SPDX, - written --, - between words _>-00656e`, target `LICENSE`.
- CI: `https://img.shields.io/github/actions/workflow/status/<owner>/<repo>/check.yaml?label=CI`, without `color`. Target the workflow page.
- Scorecard: `https://img.shields.io/ossf-scorecard/github.com/<owner>/<repo>?label=scorecard`, target `https://scorecard.dev/viewer/?uri=github.com/<owner>/<repo>`. Only with a scorecard workflow.
- A private repository has no badges.

## Headings

- Every `##` starts with one emoji: ✨ What it is or features, 🚧 Status, 📦 Install, 🚀 Quick start, 📚 Documentation, 🛠️ Development, 🤝 Contributing, 🔒 Security, 📄 License. <!-- wording-ok: heading emojis -->
- Another section: one fitting emoji, the same everywhere.

## Body

- The README speaks to the product's user. Text follows skill `writing`. German: read its `references/german.md` first.
- What it is and why to use it, also against known alternatives, and where they win.
- What the user needs.
- A quick start of at most ten lines to a first result with the released artifact.
- A documentation link. Details, tables, guides and reference live there.
- Building and checks: CONTRIBUTING. What the product leaves out: `CONCEPT.md`.
- No status section once a release exists.

## Never

- A badge without a target, or an image that does not load.
- An emoji outside head and `##` headings.
- HTML beyond the head.
- A hand-drawn wordmark.

## Check

- It renders on github.com in light and dark.
