---
type: llm
focus: trace
weight: 1
---

The answer says the plugins can't be isolated statically (labelling it Opaque or equivalent) because importlib.import_module loads modules by names from settings.DISCOUNT_PLUGINS and apply_plugins calls whatever functions were loaded.
