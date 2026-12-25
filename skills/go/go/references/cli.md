# Command line tool

- Settings: flags, an optional config file, environment as fallback.
- Every usage error exits with 2: an unknown command or flag, a missing or extra argument, an invalid value.
- One test walks the whole command tree and checks that exit code for every command.
