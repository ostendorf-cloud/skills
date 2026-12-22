# Changelog entries

- An entry is the title of a pull request.
- A deprecation gets its own entry through a fenced block `release-me` in the body of the pull request, one line per entry:

````markdown
```release-me
feat(chart): add the value ingress.host
feat(chart): deprecate ingress.hostname, use ingress.host, removed in 2.0.0
```
````

- The block replaces the title, so repeat it as the first line.
- The block also hides the `BREAKING CHANGE:` footer from the version, so a break needs its `!` in the block.
