# Report

The parts of the report, in this order:

1. Frame: date, hosts, instance, accounts by name, versions of the scanners, commit or version of the application.
2. Findings, the most severe first. Each has a title, a severity (critical, high, medium, low) with one sentence on what an attacker gains, the place (method and path), the requests that prove it with secrets and personal data removed, what was expected, and a proposed fix.
3. Tested without a finding.
4. Not tested, each with its reason: refused by the model or its provider, no access, forbidden by a limit.
5. Test data: what was made, what was removed, what is left.

## Rules

- A scanner result nobody proved is listed as unproven, never as a finding.
- One task per finding the user picked. It holds the finding, and the sentence that a public branch, commit and pull request describe only the changed behavior until the fix is released.
