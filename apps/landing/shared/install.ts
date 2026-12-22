// SPDX-License-Identifier: Apache-2.0

// The ways to install the skills, as the page shows them. The commands are the ones of the page
// "Install the skills" in the documentation (docs/01.getting-started/2.install.md). A test keeps
// the two equal: tests/install.test.ts. The words around a command are in the message files.

export const installMethods = ['claude', 'codex', 'antigravity', 'cli', 'copy', 'link'] as const
export type InstallMethod = (typeof installMethods)[number]
export const defaultInstallMethod: InstallMethod = 'claude'

/** The key of the stored choice in the browser. */
export const installStorageKey = 'skills_install'

export const installCommands: Record<InstallMethod, string[]> = {
  claude: [
    'claude plugin marketplace add ostendorf-cloud/skills',
    'claude plugin install ostendorf-cloud-skills@ostendorf-cloud-skills',
  ],
  codex: [
    'codex plugin marketplace add ostendorf-cloud/skills',
    'codex plugin add ostendorf-cloud-skills@ostendorf-cloud-skills',
  ],
  antigravity: ['agy plugin install https://github.com/ostendorf-cloud/skills'],
  cli: ['npx skills add ostendorf-cloud/skills -a claude-code -a codex -a antigravity'],
  copy: [
    'git clone https://github.com/ostendorf-cloud/skills.git',
    'mkdir -p .claude/skills',
    'cp -R skills/skills/repo/github-actions .claude/skills/',
  ],
  link: [
    'git clone https://github.com/ostendorf-cloud/skills.git ~/skills',
    'mkdir -p ~/.claude/skills',
    'ln -s ~/skills/skills/repo/github-actions ~/.claude/skills/github-actions',
  ],
}

export function isInstallMethod(value: unknown): value is InstallMethod {
  return typeof value === 'string' && (installMethods as readonly string[]).includes(value)
}
