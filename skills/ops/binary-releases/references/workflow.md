# Jobs of a binary release

The jobs follow the job `release` in the same workflow. Trigger, App token and checkout: `references/workflow.md` of the skill `releases`.

- `assets` and `publish` run only when the output `tags` is not empty and the event is not `pull_request`. A signature made in a label run names `refs/pull/<n>/merge`, and the verify command of the README then fails.
- A draft that a label run left behind is resumed by the next push to the default branch.
- `gh` uploads and publishes, with the App token limited to `contents: write`. `goreleaser` finds a release by its tag and cannot see a draft.

## assets

- Permissions of the job: `id-token: write` and `attestations: write`. The App token does the rest.
- One script does this for each tag, and skips a tag whose release is already public:
  1. Check out the tag in a git worktree of its own.
  2. Run `goreleaser release --clean --skip=announce,validate,publish` with `GORELEASER_CURRENT_TAG` set to the tag.
  3. Fail when an archive, the checksums file or its `.sigstore.json` is missing.
  4. Run `gh release upload <tag> <files> --clobber`, so a second run replaces the files.
- Then `actions/attest-build-provenance` attests the archives and the checksums file, with `continue-on-error: true`. It is skipped when the script built nothing.

## publish

- Needs `assets` and every other job that can stop the release, for example an image build.
- It reads the state of every release first, then runs `gh release edit <tag> --draft=false` for each draft.
- No other job makes a release public.
