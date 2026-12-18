# Install the skills

Every method below installs the same skills from `ostendorf-cloud/skills`. Pick one.

| Method | Scope | Updates |
|---|---|---|
| [Claude Code plugin](#claude-code-plugin) | A person or a repository | Automatic, when turned on |
| [skills CLI](#skills-cli) | A repository or a person | `npx skills update` |
| [Copy](#copy-into-skills) | A repository or a person | By hand |
| [Link](#link-into-skills) | A repository or a person | `git pull` in your clone |

## Claude Code plugin

The repository is a plugin and a marketplace, both named `ostendorf-cloud-skills`. The skills appear as `/ostendorf-cloud-skills:<skill>`.

For yourself, in every project:

```sh
claude plugin marketplace add ostendorf-cloud/skills
claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills
```

For everyone in a repository, add `--scope project` to both commands and commit the `.claude/settings.json` they write. Each collaborator runs the install command once per clone. The committed file looks like this:

```json
{
  "extraKnownMarketplaces": {
    "ostendorf-cloud-skills": {
      "source": { "source": "github", "repo": "ostendorf-cloud/skills" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "ostendorf-cloud-skills@ostendorf-cloud-skills": true
  }
}
```

To try the skills in one session from a checkout:

```sh
claude --plugin-dir /path/to/skills
```

## skills CLI

The `skills` CLI of [skills.sh](https://skills.sh) needs Node.js 22.20 or newer. It finds the skills in `skills/<group>/<name>/SKILL.md`.

List the skills without installing:

```sh
npx skills add ostendorf-cloud/skills --list
```

Install all skills into the current project, or into your user directory with `-g`:

```sh
npx skills add ostendorf-cloud/skills
npx skills add ostendorf-cloud/skills -g
```

Install single skills for Claude Code only:

```sh
npx skills add ostendorf-cloud/skills --skill commit --skill pull-request -a claude-code
```

Update later with `npx skills update`.

## Copy into skills

Claude Code reads `.claude/skills/<name>/SKILL.md` in a project and `~/.claude/skills/<name>/SKILL.md` for a person. A skill directory sits directly in `skills/`, without the group directory. Copy the skill directory itself:

```sh
git clone https://github.com/ostendorf-cloud/skills.git
mkdir -p .claude/skills
cp -R skills/skills/repo/github-actions .claude/skills/
```

For a person, copy to `~/.claude/skills/` instead. Repeat the copy after every change in this repository.

## Link into skills

Claude Code follows a symbolic link to a skill directory in these locations. A link stays current with `git pull` in your clone.

```sh
git clone https://github.com/ostendorf-cloud/skills.git ~/skills
mkdir -p ~/.claude/skills
ln -s ~/skills/skills/repo/github-actions ~/.claude/skills/github-actions
```

Link into `.claude/skills/` of a project the same way to share the skill with that project.
