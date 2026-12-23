# Map of the affected checks

- The map is `.github/affected-checks.json`. A repository may split it into several files `.github/affected-checks*.json`: the script merges them and joins the lists of the same key.
- A key is the name of a check, its value a list of path globs. `**` matches across directories, `*` within one. A glob with `!` in front takes files out again.
- The key `always` lists the paths that affect every check: `Taskfile.yaml`, `mise.toml`, the check workflow and the map.
- A check that reads the whole repository or the commits has `["**"]`.
- A check lists its own script and configuration too.
- Every check runs on an event other than a pull request, and when the changed files cannot be read.
- A map that is missing or invalid fails the first job.
- A test fails when a check job has no key in the map.

```json
{
  "always": ["Taskfile.yaml", "mise.toml", ".github/workflows/check.yaml", ".github/affected-checks*.json"],
  "actions-lint": [".github/workflows/**", ".github/actionlint.yaml"],
  "commit-subjects": ["**"],
  "go-mod": ["**/*.go", "go.mod", "go.sum"]
}
```
