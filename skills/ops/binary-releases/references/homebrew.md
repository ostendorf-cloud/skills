# Homebrew formula

- Needs a public repository, because Homebrew downloads without a login, and a license, because the formula names one.
- The tap is a repository of the user. Its name, the App and the sign-off identity are configuration.
- A script in the tap renders the formula from the checksums file of the public release. The tool's repository holds no template.
- The formula covers darwin and linux, each on amd64 and arm64.
- The description has at most 80 characters. While it is empty, nothing is published.

## Job `homebrew`

- Needs `publish`, because the script reads the public download address.
- Same condition as `publish`, and skipped for a pre-release: the tag contains `-`.
- `continue-on-error: true`. A failure leaves the release public, and the next release writes the formula again.
- Its App token is limited to the tap with `contents: write`. The App is installed on the tap.
- It checks out the tap at a pinned commit to get the script. Move the pin when the script changes.
- The script writes the formula through the GitHub Contents API, so GitHub signs the commit.
