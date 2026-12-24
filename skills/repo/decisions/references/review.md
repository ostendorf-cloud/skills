# Review of a folder with too many records

1. Read every `accepted` and every `proposed` record and put it through the list in `SKILL.md`.
2. Write a table with one line per record: number, title, result, target, reason. The results are in the table below.
3. Show the table to the user and wait for approval. Change nothing before.
4. When a rule moves to a skill, `CONCEPT.md` or the repository `decisions`, merge it there first.
5. Change all records of the repository in one pull request, with the approved table in its description.

| Result | When | What changes |
|---|---|---|
| keep | It passes the list | nothing, except that `proposed` becomes `accepted` |
| reword | It passes, but is unclear or too long | the text, never the decision. `status` and `date` stay, except that `proposed` becomes `accepted` |
| merge | Several records make one choice | one new record. The old ones get `status: superseded` and `superseded_by` |
| move | The rule belongs in a skill, `CONCEPT.md` or the repository `decisions` | `status: retired`, `retired_to` names the new place |
| drop | Nothing needs it any more, or a page under `docs/` or a README already states the rule | `status: retired`, `retired_to: nothing, <reason>`. The reason names that page |
| open | It is `proposed` and not carried out. This result comes before all others | nothing. The user decides on it |

A record that leaves keeps its file, number and text.
