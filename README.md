<div align="center">

<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/wordmark-dark.svg">
    <img src=".github/assets/wordmark.svg" alt="skills" height="48">
  </picture>
</h1>

**Convention skills for Claude Code, Codex and Antigravity, one short skill per topic**

[![Release](https://img.shields.io/github/v/release/ostendorf-cloud/skills?style=flat-square&labelColor=24292f&color=00656e)](https://github.com/ostendorf-cloud/skills/releases/latest)
[![License](https://img.shields.io/badge/license-Apache--2.0-00656e?style=flat-square&labelColor=24292f)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/ostendorf-cloud/skills/check.yaml?label=CI&style=flat-square&labelColor=24292f)](https://github.com/ostendorf-cloud/skills/actions/workflows/check.yaml)
[![Scorecard](https://img.shields.io/ossf-scorecard/github.com/ostendorf-cloud/skills?label=scorecard&style=flat-square&labelColor=24292f&color=00656e)](https://scorecard.dev/viewer/?uri=github.com/ostendorf-cloud/skills)

**[📚 Documentation](docs/01.getting-started/1.what-are-skills.md)** · **[🤝 Contributing](CONTRIBUTING.md)** · **[🔒 Security](SECURITY.md)**

</div>

---

## ✨ What it is

skills is a collection of 65 skills in 14 groups. A skill is a Markdown file with the rules for one topic, such as commits, Go tests, Helm charts or Postgres. A coding agent reads the name and description of every installed skill and loads the body of a skill when a task matches it. In Claude Code, a copied skill with `paths` is listed only once a matching file is in use.

A second plugin in the same marketplace, [guardrails](docs/02.guides/5.guardrails.md), blocks a printed or committed secret, a push to the default branch and a commit against the rules in Claude Code, Codex and Antigravity. It also has hooks for GitHub Copilot CLI, which are untried. The skills plugin brings no hooks.

## 💡 Why use it

- You write the conventions once and every repository gets them. A `CLAUDE.md` holds the facts of one project and is read at the start of each session.
- A skill costs context only when it applies. Every body has at most 300 words, every description at most 240 characters and every reference at most 800 words. `task check:size` enforces all three limits in CI.
- The skills hold no names of a person, host or organization, so you can use them as they are or copy a skill and change it.
- The rules are opinionated, for example signed commits with a sign-off. Each rule lives in one skill.

The [comparison](docs/01.getting-started/3.compare.md) sets the skills next to a hand-written `CLAUDE.md` or `AGENTS.md`, the skills of Anthropic and obra/superpowers. It cites its sources, was checked on 2026-12-22 and says when another choice is better. Examples: `AGENTS.md` is read by more coding agents than the three these skills are documented for, and anthropics/skills has the document skills for docx, pdf, pptx and xlsx.

## 📋 What you need

- Claude Code, Codex or Antigravity.
- Git and network access to GitHub.
- For the `skills` CLI instead: Node.js 22.20 or newer.

## 🚀 Quick start

Install the plugin for yourself with the commands of your program:

```sh
# Claude Code
claude plugin marketplace add ostendorf-cloud/skills
claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills
# Codex
codex plugin marketplace add ostendorf-cloud/skills
codex plugin add ostendorf-cloud-skills@ostendorf-cloud-skills
# Antigravity
agy plugin install https://github.com/ostendorf-cloud/skills
```

Codex needs [one setting](docs/01.getting-started/2.install.md#codex-plugin) to see the skill descriptions. The [installation guide](docs/01.getting-started/2.install.md) also covers one repository, the `skills` CLI, a copy and a link.

## 📚 Documentation

The [documentation](docs/01.getting-started/1.what-are-skills.md) lists every skill with the description that decides when it loads.

## 🤝 Contributing

To change a skill or run the checks, see [CONTRIBUTING.md](CONTRIBUTING.md).

## 📄 License

[Apache-2.0](LICENSE). The legal texts of the landing page are not part of it: [NOTICE](NOTICE).
