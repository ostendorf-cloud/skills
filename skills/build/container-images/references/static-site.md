# Prerendered site

- Build once for all deployments. A value that differs per deployment, such as a link or the base path, is set when the container starts, never by a rebuild.
- The file server writes these values, as its own documentation describes.
- `build/<image>/build.env` holds the environment of the build. The build task and the `Containerfile` both read it, and neither repeats a value. It holds no secret.
- The build stage fails on a nonzero exit code and on a logged `ERROR` line. `nuxt generate` can log one and exit 0.
- Write the log to a file, keep the exit code, print the log, then test both. A pipe into `tee` or `grep` loses the exit code.
