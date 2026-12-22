---
tags: [blindspot-detector]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

We're about to ship a change to run_payout_batch in app/worker.py: it moves the FX conversion to the new provider (FX_PROVIDER_URL) and adds the MIN_PAYOUT_CENTS threshold. If this fails or degrades in production, will we notice, and how fast? The workspace is in the current folder.
