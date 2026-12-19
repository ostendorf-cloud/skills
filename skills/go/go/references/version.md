# Version

- The flag `--version` and the subcommand `version` print the same text on standard output and exit 0.
- Both need no configuration and no network.
- The text is one line, `<name> <version>`, optionally followed by the commit in parentheses.
- `-v` is not the version flag when the program uses it for verbose.
- The version comes from the build (`-ldflags -X`), never from a file read at run time.
