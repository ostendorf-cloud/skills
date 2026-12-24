# Install and verify in the README

The section Install names the archives (`<name>_<os>_<arch>.tar.gz`, `.zip` on Windows) and these commands. The user needs `cosign` 3 or newer.

```sh
cosign verify-blob <name>_<version>_checksums.txt \
  --bundle <name>_<version>_checksums.txt.sigstore.json \
  --certificate-identity https://github.com/<owner>/<name>/.github/workflows/release.yaml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
sha256sum --ignore-missing --check <name>_<version>_checksums.txt
gh attestation verify <name>_<os>_<arch>.tar.gz --repo <owner>/<name>
```

- The README says what each command proves: the release workflow made the checksums file, the archive is listed in it, the workflow built the archive.
- The README says that a release can lack the attestation, because a failed one does not stop the release.
- The identity names the workflow file and the default branch. Change it when one of them changes.
