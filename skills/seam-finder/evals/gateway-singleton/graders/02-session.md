---
type: llm
focus: trace
weight: 1
---

The answer says charge() posts through self._session, a requests.Session created in __init__, and suggests Parameterize Constructor (accepting a session) or patching requests at the billing.gateway import boundary as a stopgap.
