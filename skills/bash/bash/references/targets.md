# Target systems

Read the rows of the systems the script needs. Rows add up.

## Bash 3.2 (macOS)

| Missing | Instead |
|---|---|
| `declare -A` | A `case` function, or Python |
| `mapfile`, `readarray` | `while IFS= read -r line; do ...; done < <(cmd)` |
| `${x,,}`, `${x^^}` | `tr '[:upper:]' '[:lower:]'` |
| `local -n`, `${x@Q}`, `wait -n`, `globstar` | Rewrite without it |
| `&>>`, <code>&#124;&</code> | `>>file 2>&1`, <code>2>&1 &#124;</code> |
| `${a[-1]}` | `${a[${#a[@]}-1]}` |
| `"${a[@]}"` of an empty array under `set -u` | `${a[@]+"${a[@]}"}` |

## BSD tools (macOS)

| Differs | Instead |
|---|---|
| `sed -i` needs a suffix | Write to a temporary file, then `mv` |
| `date -d`, `stat -c`, `grep -P` | POSIX options, or Python |
| `timeout` is missing | The timeout option of the program |

## sh without Bash (Alpine, BusyBox)

- Start with `set -eu`, then `if (set -o pipefail) 2>/dev/null; then set -o pipefail; fi`.
- No arrays: `set -- "$@" "$item"` builds an argument list.
- No `[[ ]]`, `(( ))`, `<( )`, `< <<`, `source`, `function`, `$'...'`.
- No `local`: a function with its own variables has a subshell body, `name() ( ... )`. `exit` in it ends only the function.
- BusyBox tools have fewer options than GNU. Use the options POSIX names.
- `shellcheck` reads the shebang and reports Bash features. It does not report features newer than Bash 3.2.
- `bats` itself needs Bash: install it in the test image and call the script with `sh`.
