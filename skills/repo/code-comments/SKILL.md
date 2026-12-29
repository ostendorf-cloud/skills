---
name: code-comments
description: "Rules for keeping, updating and removing code comments. Use when writing, changing or reviewing code."
license: Apache-2.0
---

# code-comments

- Leave generated files alone.
- Use a clearer name, a type or a test instead of narrating the code.
- Limit comment cleanup to the code you already need to change.
- Before deleting a comment, verify that no tool reads it.
- Keep license lines and documentation comments for public library APIs.
- Keep reasons the code cannot show, hazards, invariants and links to dependency bugs behind workarounds.
- Preserve build tags, lint exceptions with their reasons, sqlc annotations and template markers.
- Preserve chart value documentation and versions beside pinned hashes.
- Remove redundant comments beside the code you change.
- Replace lists, counts and behavior summaries that can drift with a pointer to the source or a test.
- If a nearby comment is out of date, correct or remove it in the same commit.
- Put rules for agents in checks where possible and in skills otherwise.

## Never

- Do not make a change solely to remove comments.
- Do not put instructions for agents in code comments.
- Do not ask for more comments in review.
