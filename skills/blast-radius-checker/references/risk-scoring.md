# Risk scoring

The scores are words, not decimals, because the evidence rarely supports more. Every result can be recomputed from this page. `scripts/blast_graph.py` applies the same rules.

## Step 1: rate each failure

**Severity** is what the consequence costs. Business importance is counted here and nowhere else. Ask whether harm remains after the fix ships.

| Severity | Meaning |
| :-- | :-- |
| **severe** | Lasting harm: money wrongly charged, paid or booked; legal, safety or security exposure; data lost for good; a core service down |
| **major** | Wrong figures reach decisions, customers or other systems, or an important workflow stops; repair takes real effort (corrections, re-runs, apologies) |
| **moderate** | Delayed or degraded; recovers fully once fixed, with little effort (a backlog that drains, a page that recovers) |
| **minor** | Cosmetic, or only affects the person making the change |

Rate the harm you can see evidence for. If it might be worse in a consumer you couldn't look at, list that consumer as potential instead of raising the severity.

**Likelihood** is how sure it is to happen.

| Likelihood | Meaning |
| :-- | :-- |
| **certain** | Deterministic. The code you read makes it unavoidable in normal operation, and the link is verified. If that depends on production matching what you read (database engine, version, config), state the assumption next to it. If it depends on data or a schedule you couldn't confirm, use likely. |
| **likely** | Happens in normal use, but one step is assumed |
| **possible** | Needs a particular condition that does occur |
| **unlikely** | Needs an unusual combination |

**Detection** is whether anyone will notice before the damage is done.

| Detection | Meaning |
| :-- | :-- |
| **blocked** | An automated check that covers this exact path stops it before production. You have to have seen the check. "They probably have tests" doesn't count. |
| **loud** | It reaches someone quickly in production: an error that alerts, a screen visibly broken (an error or empty page, not a plausible-looking wrong value), a value a person checks before using it |
| **silent** | It carries on with wrong, missing or stale data, or quietly stops (a stuck consumer, a skipped job) with only a log line or nothing |

## Step 2: look up the level

| | unlikely | possible | likely | certain |
| :-- | :-- | :-- | :-- | :-- |
| **severe** | MEDIUM | HIGH | CRITICAL | CRITICAL |
| **major** | LOW | MEDIUM | HIGH | HIGH |
| **moderate** | LOW | LOW | MEDIUM | MEDIUM |
| **minor** | LOW | LOW | LOW | LOW |

Then adjust for detection: **silent** raises it one level (except minor), **blocked** lowers it one level, **loud** leaves it alone.

A consumer's risk is its worst failure. Don't average: ten harmless consumers do not dilute one that issues wrong invoices.

## Step 3: overall risk

Start from the highest consumer level. If that is MEDIUM or above, raise it **one** level, once, when any of these holds, and name the reason. Mention the reasons even when the level is already CRITICAL.

- **Timing**: an affected job, billing run, report or meeting happens within 72 hours after the change ships, or it ships when the owners won't be around to notice (an evening, a weekend, a holiday).
- **Hard to reverse**: rolling back loses data, or wrong results have already left the company.
- **Wide**: five or more consumers are at MEDIUM or above.

If nothing was found, the risk is **NONE FOUND**, which is not the same as LOW.

## Confidence and coverage

**Confidence** belongs to each link: verified is High, inferred is Medium, potential is Low. A chain is only as strong as its weakest link. Overall confidence is that of the best-supported failure at the highest level. With no findings, write "n/a".

**Coverage** belongs to the investigation. Count only systems where a consumer of this target could live.

| Coverage | Meaning |
| :-- | :-- |
| **Full** | Every relevant system was searched |
| **Partial** | Some relevant system was only partly searched, or unreachable |
| **Thin** | No Ring 1 system was fully searched, or the main system was unreachable |

The **main system** is the one that would show most consumers: the code for a column or API field, the broker for an event, and the access log or runtime environment for a secret or variable.

Report coverage as a count ("4 of 6 relevant systems searched"), not a percentage. Nobody knows how many consumers the missing systems hold. With partial or thin coverage, the risk is a minimum, so write "at least HIGH". At CRITICAL, or with NONE FOUND, leave out "at least".

## Release recommendation

Take the first row that applies:

| Situation | Recommendation |
| :-- | :-- |
| Overall CRITICAL | **DO NOT SHIP AS PROPOSED**. Say what to change, and the level you would expect afterwards. |
| Overall HIGH | **SHIP WITH CONDITIONS**. List each one; all must be done before deployment. If coverage is not full, closing the gaps is one of them. |
| Coverage is thin | **NOT ENOUGH EVIDENCE**. Say what to check, and who can. |
| Overall MEDIUM | **SHIP WITH CONDITIONS**, as above. |
| Coverage is partial | **SHIP WITH CONDITIONS**. The condition is closing the named gaps. |
| Otherwise | **SHIP** |

This is advice. The person who owns the change decides. If mitigations would lower the risk, give the expected level as "if all conditions are met", because nobody has tested that yet.

## Ranking the consumers

List consumers by risk level, then by how many others depend on them, then by hops from the target, then by ring. A view feeding nine reports comes before a script with the same level and no readers. Members of a cycle don't count each other as dependants.
