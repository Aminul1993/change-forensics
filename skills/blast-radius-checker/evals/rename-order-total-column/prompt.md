---
tags: [blast-radius-checker]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

We're renaming `orders.total_amount` to `gross_amount` in orders-api. The model, the migration, the API response and the order.completed event all switch to the new name in the same PR. Plan is to ship it Monday at 08:30. What breaks if we do this? The whole workspace is in the current folder.
