# Settings of goreleaser

| Key in `.goreleaser.yaml` | Value |
|---|---|
| `builds[].env` | `CGO_ENABLED=0` |
| `builds[].goos` | `darwin`, `linux`, `windows` |
| `builds[].goarch` | `amd64`, `arm64` |
| `builds[].ldflags` | `-s -w -X main.version={{ .Version }} -X main.revision={{ .ShortCommit }}` |
| `archives[].formats` | `tar.gz`, for `windows` `zip` through `format_overrides` |
| `archives[].name_template` | `{{ .ProjectName }}_{{ .Os }}_{{ .Arch }}` |
| `checksum.name_template` | `{{ .ProjectName }}_{{ .Version }}_checksums.txt` |
| `release.disable` | `true` |

- The variables in `ldflags` are the ones `cmd/<name>/main.go` declares. What the program prints: skill `go`.
- The signature is a bundle that holds the certificate too:

```yaml
signs:
  - id: checksums
    cmd: cosign
    artifacts: checksum
    signature: "${artifact}.sigstore.json"
    args: [sign-blob, --yes, "--bundle=${signature}", "${artifact}"]
```

- `mise.toml` pins `goreleaser` and `cosign`.
