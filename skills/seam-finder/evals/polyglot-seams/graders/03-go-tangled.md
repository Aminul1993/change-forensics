---
type: llm
focus: trace
weight: 1
---

The answer says time.Now and http.Get are called inline in Syncer.Run and Go can't replace them at run time, and suggests a minimal seam such as an interface, a function-typed variable or an httptest server.
