# Base image in an ARG

For `ARG BASE=<image>:<tag>@<digest>` with `FROM ${BASE}`. The regex manager updates tag and digest. The rule turns the `dockerfile` manager off for the same image, so that only one manager reads it.

```json
{
  "customManagers": [
    {
      "customType": "regex",
      "managerFilePatterns": ["/^build/[^/]+/Containerfile$/"],
      "matchStrings": [
        "ARG BASE=(?<depName>[^:@\\s]+):(?<currentValue>[^@\\s]+)@(?<currentDigest>sha256:[a-f0-9]{64})"
      ],
      "datasourceTemplate": "docker"
    }
  ],
  "packageRules": [
    {
      "matchManagers": ["dockerfile"],
      "matchPackageNames": ["registry.example.com/web/base"],
      "enabled": false
    }
  ]
}
```
