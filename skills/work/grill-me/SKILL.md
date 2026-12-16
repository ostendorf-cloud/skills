---
name: grill-me
description: "A relentless interview to sharpen a plan, a decision, a convention or a design. Use when the user wants to be grilled or to stress-test their thinking, and before writing anything that rests on unconfirmed assumptions."
argument-hint: "[topic]"
license: Apache-2.0
metadata:
  credits: "Adapted from the skills grill-me and grilling in mattpocock/skills, MIT, Copyright (c) Matt Pocock, https://github.com/mattpocock/skills."
---

# grill-me

Interview the user relentlessly until you reach a shared understanding. Map this as a design tree: every decision branches into the decisions that hang off it.

Work the tree in rounds. The frontier is every decision whose prerequisites are settled: the questions you can ask now without guessing at answers you have not heard yet. Ask the whole frontier in one round. Number each question and give your recommended answer. Then wait for the answers.

Format of a round:

```
**Q1** - **<question title>**: <question body, with the choices>

Recommended: <your answer>

---

**Q2** - **<question title>**: <question body, with the choices>

Recommended: <your answer>
```

Word each question so that "yes" accepts your recommended answer.

Each round reshapes the tree. Settled decisions push the frontier outward and unblock the questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a later round.

Finding facts is your job, never the user's. When a question needs a fact from the environment, send a subagent with a fresh context to find it. Do not ask the user for anything you could look up. The decisions are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch visited, every fact looked up, nothing silently assumed. Do not act on it until the user confirms that you have reached a shared understanding.
