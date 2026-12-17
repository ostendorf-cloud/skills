# skills

Convention skills for coding agents, packaged as one Claude Code plugin. Each skill is short on purpose: it loads into the context of a model.

One skill per topic lives under `skills/<group>/<name>/SKILL.md`. A skill that belongs to file types names them in `paths`.

## Quick start

For one session, from a checkout:

```sh
claude --plugin-dir /path/to/skills
```

For a repository, commit this as `.claude/settings.json`, with the owner of this repository in place of `OWNER`:

```json
{
  "extraKnownMarketplaces": {
    "ostendorf-cloud-skills": {
      "source": { "source": "github", "repo": "OWNER/skills" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "ostendorf-cloud-skills@ostendorf-cloud-skills": true
  }
}
```

Then, once per clone:

```sh
claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills --scope project
```

To change a skill, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Apache-2.0.
