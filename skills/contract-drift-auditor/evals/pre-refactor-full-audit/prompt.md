---
tags: [contract-drift-auditor]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

We're about to split the courier API out into its own service and want to treat openapi.yaml, .env.example and the Kubernetes manifests in deploy/k8s as the contract for the new team. Before we rely on them: do they actually match the code? Audit the whole thing. The workspace is in the current folder.
