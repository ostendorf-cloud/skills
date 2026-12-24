# Go library

A module that other repositories import.

- The public package is at the module root. Code that importers must not use goes into `internal/<domain>/`.
- Its name is the repository name without the suffix `-go` and without hyphens: `example-client-go` gives `exampleclient`.
- When that gives a Go keyword or `main`, ask the user for another repository name.
- Changes to exported names: skill `compatibility`. Tests: `go-testing`. Release: `releases`.
