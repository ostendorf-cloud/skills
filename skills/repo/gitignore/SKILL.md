---
name: gitignore
description: "How .gitignore files are kept: maintained with gitignore-sync, stacks chosen for what the repository contains, own lines below the managed region. Use when creating or changing a .gitignore or ignoring a file."
paths: "**/.gitignore"
license: Apache-2.0
---

# gitignore

- `.gitignore` files are maintained with `gitignore-sync`, pinned exactly in `mise.toml` as `"github:kirchDev/gitignore-sync"`.
- One `.gitignore` at the repository root holds the managed region. A further one exists only where a tool demands it.
- Create it with `gitignore-sync init --stacks=<list>`. Preview with `--dry-run`. The stacks are recorded in the `# stacks:` line of the region.
- Choose stacks for what the repository contains: languages, tools, editors, operating systems. `gitignore-sync init --dry-run` proposes from committed files. `gitignore-sync list` names every stack.
- Change stacks with `gitignore-sync add <stack>` and `gitignore-sync remove <stack>`.
- Own lines go below the region. A comment above each group says why.
- Secrets and local state are ignored in every repository. Stack `dotenv` covers `.env`, stack `tofu` covers state and `*.tfvars`. Write what no stack covers as own lines: `*.pem`, `*.key`, `.tmp/`.
- The task `gitignore:sync` runs `gitignore-sync sync`. It brings in newer template versions after a tool update.
- The check `check:gitignore` runs `gitignore-sync check`. It exits 1 when the file is out of sync. CI has the job `gitignore`.

## Never

- Edit inside the region. The next `sync` moves hand-typed lines below it.
- Paste a template, or generate a file once with a generator.
- Ignore a file that is already tracked. Remove it with `git rm --cached`.
- Ignore a lockfile.
- Declare a stack the repository does not use.

## Check

- `task check:gitignore` passes.
- `git ls-files --cached --ignored --exclude-standard` prints nothing.
