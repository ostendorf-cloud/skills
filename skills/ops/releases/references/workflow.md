# Release workflow

- The workflow runs on `push` to the default branch and on `pull_request` with `labeled` and `unlabeled`. A label run handles only release pull requests of the repository itself.
- The job mints a GitHub App token and checks out with it, with `fetch-depth: 0` and `persist-credentials: false`. A label run checks out the base branch.
- The App token has `contents: write`, `pull-requests: write` and `issues: write`. The job keeps `contents: read`.
- A step that builds or publishes runs only when the action output `tags` is not empty.
