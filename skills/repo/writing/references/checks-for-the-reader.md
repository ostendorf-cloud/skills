# Checks for the reader

A text never holds a prose checklist: no "check that", "make sure" or "before you apply, look at". A reader does not work through such a list.

What the reader must verify becomes one of three things:

- A read-only command, with the output it prints when all is well.
- A value in a table, such as the exact API routes a token needs.
- Nothing. It is left out.

Rules:

- Never send the reader to another section to find a checklist.
- A message to a person never says that a checklist is in a document. It gives the command or the value.
- A hard safety fact stays, short: what destroys data and what cannot be undone.

Bad: "Make sure the token can reach the API before you apply."

Good: "`app check` prints `token ok` when the token works."
