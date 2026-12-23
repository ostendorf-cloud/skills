# Checks of a Go module

| Check | Command |
|---|---|
| `go-mod` | `go mod tidy -diff` |
| `go-vuln` | `govulncheck ./...` |

With a `.goreleaser.yaml` also:

| Check | Command |
|---|---|
| `goreleaser` | `goreleaser check` |
| `release-build` | `goreleaser release --snapshot --clean --skip=sign` |

- `release-build` writes only into the ignored directory `dist/`.
- `--skip=sign`: a keyless signature would start an interactive sign-in.
