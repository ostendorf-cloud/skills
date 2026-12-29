# Patterns of generated prose

The patterns that make a text read generated and that need a reader, with a rewrite each. `checked-patterns.md` and `checked-patterns-german.md` hold what `task check:wording` finds: read them only for a finding.

A rewrite never swaps one stock word for another. It replaces the sentence with the fact that the sentence stood in for. When there is no such fact, the sentence goes.

## Patterns that need a reader

| Pattern | Before | After |
|---|---|---|
| A sentence that fits any product | Releases without the hassle. | One command opens the release pull request. |
| A claim that a mechanism exists | The entry types decide the version. | A feat bumps the minor version, a fix the patch version. |
| A vague actor | A command checks the setup. | `app check` tests the configuration and the token. |
| A caption in place of a name | A small app.yaml and the commands that check it | `app.yaml` |
| An adjective nobody can measure | A small, fast binary | One 9 MB binary without a runtime |
| A sentence without a verb | One file. No server. | The tool reads one file and needs no server. |
| Three items where one counts | Use it, change it and share it. | The Apache License 2.0 allows use, changes and redistribution. |
| Two nouns where one says it | the rules and conventions of the project | the rules of the project |
| A range that spans nothing | from commits to Helm charts | 41 skills in 12 groups |
| A second name for the same thing | The runner starts a job. The agent reports it. | The runner starts a job and reports it. |
| A thing that acts like a person | The cache decides what to keep. | The server keeps an entry for 60 seconds. |
| A sentence that announces | This page explains how to install the tool. | Install the tool with `mise use app`. |
| A closing sentence that sums up | With these steps the setup is complete and ready. | Open `http://localhost:8080`. The page shows the version. |
| A closing sentence that judges | This keeps the history clean. | (removed) |
| A heading that teases | The hidden cost of caching | Memory use of the cache |
| A slogan in two beats | Install once, loaded when needed | A skill loads when a task matches it |
| A question the text answers itself | Why a file? Because a file can be reviewed. | A file can be reviewed in a pull request. |
| A hedge on every fact | This can sometimes lead to slower builds. | The first build takes 40 seconds longer. |
| Every paragraph of the same shape | claim, support, takeaway, three times | Vary by what each part needs to say. |

## Formal address in German

`FORMAL_KEYS` in `scripts/check_wording.py` maps a JSON locale file to top-level keys. The check allows "Sie" inside these keys and still applies every other rule. The user decides for each text whether it keeps or gets the formal address. A comment may explain a reason the keys cannot show. A new text under a listed key also passes, so ask the user before writing it with "Sie".
