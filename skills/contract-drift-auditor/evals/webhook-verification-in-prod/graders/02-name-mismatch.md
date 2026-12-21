---
type: llm
focus: trace
weight: 1
---

The answer says deploy/k8s/secret.yaml provides WEBHOOK_SECRET, not WEBHOOK_SIGNING_SECRET, so the deployment as written in the repository doesn't set the variable the code reads.
