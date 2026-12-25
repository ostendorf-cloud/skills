# Concept

## Purpose

Coding agents need the conventions of their user in every repository. Written into each repository by hand, the copies drift apart. Here the conventions are written once and reach every repository. An agent can also break a rule it has read, so a few mistakes are blocked as well.

## Users

People who let coding agents work in several repositories and want the same rules in each.

## What it does

- Holds short skills, one per topic, such as commits, Go tests, Helm charts or PostgreSQL.
- An agent loads a skill when a task matches its description.
- Installs in Claude Code, Codex and Antigravity, as a plugin or with the `skills` CLI.
- Lists every skill on a documentation site, in English and German.
- Presents the collection on a landing page.
- Offers a second plugin, `guardrails`, for Claude Code, Codex, Antigravity and, untried, GitHub Copilot CLI, whose hooks block a printed or committed secret, a push to the default branch and a commit against the rules.
- Writes a strict sandbox and permissions for `guardrails` into one configuration folder of Claude Code, Codex, Antigravity or, untried, GitHub Copilot CLI with a script, on macOS, Linux and WSL2, and takes them back.

## What it does not do

- No facts of a single project. A skill holds rules that work in every repository, and the facts of one project belong in its `AGENTS.md`.
- No names of a person, a host or an organization in a skill. Others can use a skill as it is.
- No development workflow from idea to review, such as obra/superpowers has. The skills are conventions by topic.
- No document skills for docx, pdf, pptx or xlsx. anthropics/skills has them.
- No documented support for agents other than Claude Code, Codex and Antigravity. The documented ways to install the skills are tried with these three. Only `guardrails` also covers GitHub Copilot CLI, which is untried.
- No hooks in the skills plugin. A person who wants the skills gets no program that runs on their tool calls.
- No complete protection by `guardrails`. Its hooks read the text of a command, so a script or a variable gets past them. Branch protection on the server stays necessary.
- No `guardrails` on native Windows. The sandbox it sets up runs on macOS, Linux and WSL2.

## Basics

- A skill costs context, so it is short.
- A rule lives in one skill.
- A skill guides an agent. A hook blocks where reading a rule is not enough.
- Skills are neutral: they fit any user.
- Checks enforce the word limit and keep the owner of this repository out of the skills.
- The project wins over a skill: its decision records and its `CONCEPT.md` come first.
