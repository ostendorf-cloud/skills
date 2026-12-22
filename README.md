<div align="center">

<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/wordmark-dark.svg">
    <img src=".github/assets/wordmark.svg" alt="skills" height="48">
  </picture>
</h1>

**Convention skills for coding agents, one short skill per topic, packaged as a Claude Code plugin**

[![Release](https://img.shields.io/github/v/release/ostendorf-cloud/skills?style=flat-square&labelColor=24292f&color=00656e)](https://github.com/ostendorf-cloud/skills/releases/latest)
[![License](https://img.shields.io/badge/license-Apache--2.0-00656e?style=flat-square&labelColor=24292f)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/ostendorf-cloud/skills/check.yaml?label=CI&style=flat-square&labelColor=24292f)](https://github.com/ostendorf-cloud/skills/actions/workflows/check.yaml)
[![Scorecard](https://img.shields.io/ossf-scorecard/github.com/ostendorf-cloud/skills?label=scorecard&style=flat-square&labelColor=24292f&color=00656e)](https://scorecard.dev/viewer/?uri=github.com/ostendorf-cloud/skills)

**[📚 Documentation](docs)** · **[🤝 Contributing](CONTRIBUTING.md)** · **[🔒 Security](SECURITY.md)**

</div>

---

## ✨ What it is

skills is a collection of 58 skills in 14 groups. A skill is a Markdown file with the rules for one topic, such as commits, Go tests, Helm charts or Postgres. A coding agent reads the name and description of every installed skill and loads the body of a skill when a task or a file matches it.

A second plugin in the same marketplace, [guardrails](docs/02.guides/5.guardrails.md), blocks a printed or committed secret, a push to the default branch and a commit against the rules. The skills plugin brings no hooks.

## 💡 Why use it

- You write the conventions once and every repository gets them. A `CLAUDE.md` holds the facts of one project and is read at the start of each session.
- A skill costs context only when it applies. Every body has at most 300 words and every description at most 240 characters. `task check:size` enforces both in CI.
- The skills hold no names of a person, host or organization, so you can use them as they are or copy a skill and change it.
- The rules are opinionated, for example signed commits with a sign-off. Each rule lives in one skill.

The [comparison](docs/01.getting-started/3.compare.md) sets the skills next to a hand-written `CLAUDE.md` or `AGENTS.md`, the skills of Anthropic and obra/superpowers. It cites its sources, was checked on 2026-12-18 and says when another choice is better. Examples: `AGENTS.md` is read by most coding agents and these skills are documented for Claude Code only, and anthropics/skills has the document skills for docx, pdf, pptx and xlsx.

## 📋 What you need

- Claude Code, for the plugin install below.
- Git and network access to GitHub.
- For the `skills` CLI instead: Node.js 22.20 or newer.

## 🚀 Quick start

Install the plugin for yourself, in every project:

```sh
claude plugin marketplace add ostendorf-cloud/skills
claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills
```

To install it for one repository, add `--scope project` to both commands and commit the `.claude/settings.json` it writes. The skills appear as `/ostendorf-cloud-skills:<skill>`. The [installation guide](docs/01.getting-started/2.install.md) covers the `skills` CLI, a copy and a link.

## 📚 Documentation

The [documentation](docs) lists every skill with the description that decides when it loads.

## 🤝 Contributing

To change a skill or run the checks, see [CONTRIBUTING.md](CONTRIBUTING.md).

## 📄 License

[Apache-2.0](LICENSE).
