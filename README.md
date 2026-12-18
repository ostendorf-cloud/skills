<div align="center">

<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/wordmark-dark.svg">
    <img src=".github/assets/wordmark.svg" alt="skills" height="48">
  </picture>
</h1>

**Convention skills for coding agents, one short skill per topic, packaged as one Claude Code plugin**

[![Release](https://img.shields.io/github/v/release/ostendorf-cloud/skills?style=flat-square&labelColor=24292f&color=00656e)](https://github.com/ostendorf-cloud/skills/releases/latest)
[![License](https://img.shields.io/badge/license-Apache--2.0-00656e?style=flat-square&labelColor=24292f)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/ostendorf-cloud/skills/check.yaml?label=CI&style=flat-square&labelColor=24292f)](https://github.com/ostendorf-cloud/skills/actions/workflows/check.yaml)
[![Scorecard](https://img.shields.io/ossf-scorecard/github.com/ostendorf-cloud/skills?label=scorecard&style=flat-square&labelColor=24292f&color=00656e)](https://scorecard.dev/viewer/?uri=github.com/ostendorf-cloud/skills)

**[📚 Documentation](docs)** · **[🤝 Contributing](CONTRIBUTING.md)** · **[🔒 Security](SECURITY.md)**

</div>

---

## ✨ What it is

Each skill is short on purpose: it loads into the context of a model. One skill per topic lives under `skills/<group>/<name>/SKILL.md`. A skill that belongs to file types names them in `paths`.

## 🚀 Quick start

```sh
claude plugin marketplace add ostendorf-cloud/skills
claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills
```

Other ways to install, such as the `skills` CLI, a copy or a link: see the [documentation](docs/01.getting-started/2.install.md).

## 🛠️ Development

To change a skill, see [CONTRIBUTING.md](CONTRIBUTING.md). `task dev:docs` starts the documentation site on port 3100. `task wordmark -- <name>` writes the README wordmark of a repository.

## 📄 License

[Apache-2.0](LICENSE).
