# Other places

Check only the places the product needs. 200 means taken, 404 means not found, anything else is `unknown`. Try a name you know is taken first.

| Place | Request |
| --- | --- |
| GitHub user or organization | `https://api.github.com/users/<name>` |
| GitHub repository | `https://api.github.com/repos/<owner>/<name>` |
| npm | `https://registry.npmjs.org/<name>` |
| PyPI | `https://pypi.org/pypi/<name>/json` |
| crates.io | `https://crates.io/api/v1/crates/<name>` |
| Docker Hub organization or user | `https://hub.docker.com/v2/orgs/<name>/` and `https://hub.docker.com/v2/users/<name>/` |
| Homebrew formula | `https://formulae.brew.sh/api/formula/<name>.json` |
| Homebrew cask | `https://formulae.brew.sh/api/cask/<name>.json` |

- crates.io answers 403 to the default user agent of curl. Send a generic one: `-A 'name-check/1.0'`. No name or mail address of the user.
- A registry may refuse a name that gives 404, for example one too similar to an existing package.

## Trademarks

- Name these registers in the result, with the name to search and the classes that fit the product:
  - Germany: DPMAregister, `https://register.dpma.de/DPMAregister/marke/basis`
  - European Union: EUIPO eSearch plus, `https://euipo.europa.eu/eSearch/`
  - Many offices at once: TMview, `https://www.tmdn.org/tmview/`
- A trademark in Germany can also come from the European Union register: search both.
- The registers are search pages for a person. Report a hit only when you saw it there.
- Similar names count too, not only the same spelling. Whether one is a problem is a question for a lawyer.
