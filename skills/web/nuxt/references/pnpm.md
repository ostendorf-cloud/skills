# pnpm

Settings in `pnpm-workspace.yaml`. pnpm ignores them in `.npmrc`.

- `saveExact: true`: a new dependency is saved without a range.
- `engineStrict: true`: the install fails when a package does not support the Node version in use.
- `allowBuilds` lists each dependency that may run a build script, with `true`. A comment says why, unless the package is a compiler or bundler.
