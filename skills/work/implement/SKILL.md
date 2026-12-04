---
name: implement
description: "Claims one ready or changes-requested GitHub issue, implements it on a worktree branch through a subagent, verifies, commits, pushes and opens a draft pull request, then hands it to review. Use when asked to implement, work on, pick up or build an issue, or to address review feedback."
---

# implement

Take one issue from label to a pushed, reviewable pull request.

## When to use

- An issue carries `ai: ready` or `ai: changes requested` and needs implementing.
- Not the review of your own output: that is `work-review`.
- Draining many issues unattended: use `work-queue` instead.

## Steps

1. Pick the issue: the one named, or the highest priority eligible issue (`ready` or
   `changes requested`, no `needs triage`). An issue with `needs triage` that the request
   names, or that the user discussed and decided in this session: remove `needs triage` and
   set `ready` with the label move snippet, then go on. An issue with `needs triage` outside
   such a case: ask the user with the question tool whether it may get `ai: ready`, and start
   no work before the answer. Unattended (`CI=true`): skip the issue, never set `ready`.
2. Claim it: move the label to `working`, assign yourself when the tracker allows it. Claim
   before any work.
3. Read the issue body and the `## Plan` section or latest plan comment. Re-working a
   `changes requested` or `blocked` issue: read `work-review`'s latest verdict comment or formal
   review instead, the finding list it carries, and every file the findings name.
4. Create the branch and worktree via the `worktree` skill: `work.branch` strategy, default
   `worktree`, under `.claude/worktrees/<branch>`, branch named `<type>/<issue-number>-<slug>`.
5. Implement through a subagent, except a change of about five lines or fewer with no logic
   (text, configuration, a single value): the orchestrator makes it directly and it still
   goes through review. Code with logic or a change that needs a new or changed test always uses
   a subagent. It runs as the `implementer` agent, model from the plan's per-step override or
   config `models.implement` (default `sonnet`), scoped to the files the plan named. A rework
   round continues that same agent with a message carrying the finding list: every blocker and
   should finding goes to it. A fresh agent only when the first one is gone. The orchestrator
   judges each nit. A nit worth fixing is fixed by the orchestrator directly as a commit in the
   same pull request before the merge, with no subagent and no new review round. Any other nit
   is dropped, with no follow-up issue. A fix that changes logic is a should finding.
6. Keep the change scoped to this one issue.
7. Run the verify command from config `verify`. The change rewrote a check, a matcher or a
   gate: `testing-conventions`'s comparison requirement holds before this counts as green.
8. Verify fails and is not fixable, or the issue is ambiguous: move the label to `blocked`,
   comment the reason, stop.
9. Commit via the `commit` skill, referencing the issue, signed off where a DCO check applies.
   A brief may hand the commit step to the `implementer`. Then check its commits before the
   push, the sign-off included.
10. Push the branch.
11. Open a draft pull request via the `pr` skill, body includes `Closes #<number>`, or
    `Part of #<number>` under that skill's `Closes` rule. Re-working an existing pull request:
    update it instead of opening a second one.
12. Move the label to `review requested`. Wait for CI on the head commit here, with
    `gh pr checks <number> --watch` as one background call, before a review is spawned. Check
    the boundary path list in `work-review` and spawn `reviewer` or `reviewer-boundary`.
13. Comment a short summary on the issue via the `tldr` skill template.
14. Interactive session: ask when something is genuinely unclear before step 5.
15. Unattended session (`CI=true`): never ask, record the question as an issue comment and move
    to `blocked` instead.

## Guardrails

- Claim (`working`) before any implementation work starts.
- Label flow: `ready`, `working`, `review requested`, `done`. Exits: `changes requested`,
  `needs human`, `blocked`. List the labels after a move to confirm the result.
- Non trivial work has a plan in the issue first, via `plan`. Never in `docs/`.
- Move the label with the snippet in `~/.claude/skills/README.md`: exactly one
  `ai:` state label remains after the move.
- Never review this skill's own output, never set `done`.
- On failure or ambiguity: `blocked` with the reason as a comment, never a silent stop.
- The subagent gets a bounded file scope and the house style, not the full transcript.
- A brief that says to follow a pattern names its file and symbol, read by this session first.
  A subagent that stops because the pattern is missing did the right thing, see `agent-briefs`.
- A rework round carries the finding list, not the first pass's transcript, into the subagent.
- `CI=true` means unattended: no questions to the user, only to the issue.

## Config

Reads `.agent-skills.json` through the snippet in `~/.claude/skills/README.md`.

- `work.branch`: `worktree` or `branch:<name>`. Default `worktree`.
- `models.implement`: default `sonnet`.
- `verify`: command that proves a change is good.
- `labels.working`, `labels.reviewRequested`, `labels.blocked`, `labels.changesRequested`:
  defaults in `~/.claude/skills/README.md`.
- `pr.draft`: must be `true` for this skill's pull requests.

## References

- Branching and worktrees: `worktree` skill.
- Commit conventions: `commit` skill.
- Pull request body and labels: `pr` skill.
- The rework round's verdict and finding list, and the round cap: `work-review` skill.
- The comparison a rewritten check, matcher or gate needs: `testing-conventions` skill.
