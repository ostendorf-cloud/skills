# Question tools

Checked on 2026-12-22 from documentation and source. When a tool is missing or its schema differs, follow the session, not this table.

| Program | Tool | Does not work in | Limits per call |
| --- | --- | --- | --- |
| Claude Code | `AskUserQuestion` | subagents, mode `dontAsk`, `--permission-prompts none` | 1 to 4 questions, 2 to 4 options each |
| Codex | `request_user_input` | Default mode, `codex exec`, subagents | 3 questions, 2 to 3 options each, one choice per question |
| Antigravity | `ask_question` | print mode, subagents by default | at least 2 options each |
| GitHub Copilot in VS Code | `vscode_askQuestions` | Autopilot and `chat.autoReply`: they answer in place of the user | see the tool schema |
| GitHub Copilot CLI | `ask_user` | autopilot, `--no-ask-user` | see the tool schema |
| GitHub Copilot cloud agent | `ask_user` | always: no user is there | none |

Sources:

- Claude Code: [user input](https://code.claude.com/docs/en/agent-sdk/user-input), [permission modes](https://code.claude.com/docs/en/permission-modes), [subagents](https://code.claude.com/docs/en/sub-agents), [headless](https://code.claude.com/docs/en/headless)
- Codex: [source at rust-v0.179.0](https://github.com/openai/codex/tree/rust-v0.179.0/codex-rs)
- Antigravity: [hooks](https://antigravity.google/docs/hooks), [grill-me](https://antigravity.google/docs/commands/grill-me). Print mode comes from the program file of version 1.6.1, not from the documentation.
- GitHub Copilot: [VS Code tool](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/contrib/chat/common/tools/builtinTools/askQuestionsTool.ts), [CLI reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference), [hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference)
