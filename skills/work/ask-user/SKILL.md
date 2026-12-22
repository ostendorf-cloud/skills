---
name: ask-user
description: "How to ask the user: through the question tool of the agent program, bundled, with options and a recommendation. Use before any question to the user, and when a run without a person has an open question."
license: Apache-2.0
---

# ask-user

- Ask through the question tool of the agent program. `references/tools.md` names it for each program.
- Ask only what the user must decide. Look up everything else first.
- Bundle related questions in one call. More questions than the tool takes: several calls, first the ones that others depend on.
- Give each question at least two options. Put the recommended option first, mark it as recommended and give the reason in its description.
- Write each question so that it stands on its own: the user may see only the dialog. Name the thing it is about and what you found.
- A command the user must run is a normal message, not part of a question.
- No tool, or the tool does not work in this mode: write the questions as one message that stands on its own, numbered, with the same options and recommendation. Then end the turn and wait.
- A subagent returns its open questions to the session that started it. That session asks them.

## Without a person

- A run without a person, such as a CI job or a task runner, never opens the dialog, even when the tool is listed.
- Return the question in the way the run gives, for example a field of its result.
- The run gives no way: fail and name the question in the output.

## Never

- End a message with a question in prose while the tool works.
- Guess an answer that is the user's to give, or treat a skipped or automatic answer as a decision.
- Switch on an experimental setting to get the tool.
