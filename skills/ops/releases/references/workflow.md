# Release workflow

- The workflow runs on `push` to the default branch and on `pull_request` with `labeled` and `unlabeled`. A label run handles only release pull requests of the repository itself.
- The job mints a GitHub App token and checks out with it, with `fetch-depth: 0` and `persist-credentials: false`. A label run checks out the base branch.
- The App token has `contents: write`, `pull-requests: write` and `issues: write`. The job keeps `contents: read`.
- A step that builds or publishes runs only when the action output `tags` is not empty.
- A label event has a `concurrency` group of its own, else it displaces a waiting publish run: `group: ${{ github.event_name == 'pull_request' && 'release-label' || 'release' }}`, with `cancel-in-progress: false`.
- With a chart, `files` in `release-me.yaml` lists its `Chart.yaml` twice: `updater: helm` for `version`, and `updater: yaml` with `key: appVersion`.
