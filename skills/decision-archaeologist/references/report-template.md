# Report templates

## Narrow question

A few sentences, no headings. For example:

> `MAX_UPLOAD_MB = 25` was set on 2024-08-12 by Ravi Shah in `3c1e9a0`, pushed straight to `main` with no PR. The commit message gives the reason: "Proxy rejects bodies over 32 MB; keep uploads under it until the proxy is replaced." (Recorded.) It first shipped in v3.2.0, which the pipeline deployed to production on 2024-08-14. I found no ticket for the proxy replacement it waits on, so I can't tell whether the limit is still needed. Ravi or the platform team could say.

## Broad question

Use this structure and drop any section that would be empty or that only repeats another. Every section should make the answer clearer or more checkable. If one doesn't, cut it. Aim for under 1,000 words.

```markdown
**Answer:** <what was decided and why, in 1-3 sentences> (<Corroborated | Recorded | Inferred | Conflicted | Unrecorded>)
**Decided by:** <name, and the source that says so> | not recorded; the change was made by <name>
**Approved by:** <name and how: an approved review, a sign-off, an ADR status> (only if a source shows it)
**Status:** <live in production | merged, not deployed | reverted | superseded | temporary> (<source>, <date and kind>)
**Method:** <git_trail.py traced the history; its warnings, such as a shallow clone | traced by hand: why>

### Context
<the problem at the time, and who raised it, with sources>

### Timeline
- **YYYY-MM-DD** (decided | authored | merged | released | deployed | reverted): <what happened and why it matters> (<source>)

### Alternatives and trade-offs
| Option | What happened to it | Why | Source | Label |
| :-- | :-- | :-- | :-- | :-- |

### Reversals and later changes
<reverts, flips, superseding decisions, follow-ups promised and whether they happened>

### Does it still hold?
**<Still justified | Potentially outdated | Superseded | Partially applicable | Unsupported by the evidence>.** For each assumption: what it was, what's true now, and the source. Then: this is history, not an impact assessment, and what to check before changing it.

### Conflicting evidence
<source A says X (author, date); source B says Y (author, date); which carries more weight and why; what would settle it>

### Evidence
| Claim | Label | Source | Date | Notes |
| :-- | :-- | :-- | :-- | :-- |

### What I couldn't establish
- <gap>: <who or what could close it, and the exact question to ask>
- Not searched: <sources that couldn't be reached, and why>

### Recommended next steps
<numbered, clearly recommendations, not findings>
```

## How the sections map to a full decision record

| Asked for | Where it goes |
| :-- | :-- |
| Executive answer, classification | **Answer** line |
| Decision-makers and approvers | **Decided by**, **Approved by** |
| Current decision status | **Status** |
| Historical context, original motivation | **Context** |
| Timeline, implementation history | **Timeline** |
| Alternatives considered, trade-offs | **Alternatives and trade-offs** |
| Reversals and subsequent changes | **Reversals and later changes** |
| Does the rationale still hold? | **Does it still hold?** |
| Contradictions | **Conflicting evidence** |
| Evidence and citations | **Evidence**, plus inline citations |
| Investigation gaps | **What I couldn't establish** |
| Recommended next steps | **Recommended next steps** |

## Writing rules

- **Cite what the reader can open**: short commit hash, `PR #n`, ticket key, ADR number, `file:line`, a message permalink. If you used an export, name the file. Don't invent links.
- **Quote short**: the one or two sentences that carry the claim, verbatim and in quotation marks. Paraphrase everything else, and don't put quotation marks around a paraphrase.
- **The label sets the wording**: write "records" or "states" for Recorded, "suggests" for Inferred, and "isn't recorded" for Unrecorded. Never write "because" for an Inferred reason without "probably" and the evidence.
- **Give the kind of every date**: "merged 2025-06-03; deployed to production 2025-06-12".
- **Name people by role as the source shows it**: "Ana Lopez decided (Teams, #platform); Ravi Shah made the change."
- **Keep objections in**, with who raised them and whether anyone answered.
- **Use names or roles, not pronouns**, unless a source shows the person's own pronouns. Never infer them from a name.
- **Never reproduce a secret** from an old diff, and leave out personal remarks and emails.
- **Gaps are actionable**: "Ask Ana Lopez whether ADR-12 still applies now the proxy is gone" beats "rationale unclear".
- **Separate recommendations** from findings. A recommendation is never evidence.
