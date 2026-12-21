# Drift categories, tiers and risk

Contents: [Kinds](#kinds-of-drift) · [Tiers](#evidence-tiers) · [Checks](#what-each-scanner-check-means) · [Verifying a candidate](#verifying-a-candidate) · [Risk](#risk) · [Confidence and coverage](#confidence-and-coverage) · [Which side is right?](#which-side-is-right)

A **contract** is anything that tells someone how the code behaves without them reading the code: a spec, a schema, a template, a manifest, a migration, a test, a README, a docstring, a comment. A **drift** is a place where a contract and the code that runs disagree.

## Kinds of drift

| Kind | What is true | Typical shape | Why it hurts |
| :-- | :-- | :-- | :-- |
| **Zombie** (`zombie`) | Declared, but nothing reads, routes or enforces it | A key in `.env.example` or a ConfigMap that no code reads; an endpoint in the spec with no route; a request field the handler ignores | Operators set it and nothing happens. Clients call it and get a 404. Data sent is dropped. All silently, except the 404. |
| **Phantom** (`phantom`) | Read or routed in code, but declared nowhere a deployer or client would look | `os.getenv("X", "600")` with X in no template; a route missing from the spec; a column the migrations dropped | The fallback runs in production and nobody knows the setting exists. Generated clients can't call the route. |
| **Behavioural drift** (`behavioral`) | Both sides exist but promise different things | Docs say the default is 30, code uses 10; the spec says `maximum: 100`, the handler takes any number; the spec allows 64 characters, the column holds 32 | The contract looks right, so people rely on it. |

A renamed key usually shows up as a zombie and a phantom with similar names (`COURIER_RATE_LIMIT_PER_MIN` declared, `RATE_LIMIT_PER_MINUTE` read). Report the pair as one finding: the scanner's `similar_to` field points at the partner.

## Evidence tiers

Every finding gets exactly one tier. The tier says what you compared and how sure that comparison is. It says nothing about how bad the drift is: that is risk. Work down this list and take the first that applies.

1. **Unverified**: you could not read one side of the comparison, or what the code actually reads depends on something you could not see. Examples: the effective value comes from a secret store, a flag service or platform settings; the table is not created by any migration in the repository; the key is built at run time (`process.env[\`FEATURE_${flag}\`]`) and you couldn't resolve every value; an `envFrom` points at a Secret that isn't in the tree; a library may read the variable implicitly (AWS SDKs, OpenTelemetry). Always say what would settle it, and with which read-only command or connector.
2. **Aligned**: you read both sides and they agree, including the default, the type and the limits.
3. **Unenforced Constraint**: the contract declares a restriction (required, type, format, range, length, enum, uniqueness, authentication) and the code path accepts input that breaks it, with no check at the layer that promised it. If another layer catches it (a database `CHECK`, a `NOT NULL`), say where and what the caller gets instead (a 500 rather than a 400).
4. **Stale Documentation**: the side that disagrees is prose written for people: a README, a docs page, a runbook, a docstring, a code comment, an OpenAPI `summary` or `description`. The code is what runs; the prose describes something it no longer does, or never did.
5. **Confirmed Drift**: you read both sides at the cited lines, the code path is live (routed, imported or called), nothing you can see overrides it, and a contract that machines or operators act on disagrees with it: a spec, a JSON schema, an `.env` template, a Kubernetes, Helm or Compose manifest, a Dockerfile, a CI env block, a migration, a test, or another place in the code.

Rules that keep the tiers honest:

- **A tier labels the comparison you made, not production.** Code against migrations can be Confirmed Drift while "is the column still in the production database?" stays unknown. Put the production question in the finding's runtime effect, with its own confidence and the check that would settle it.
- **One finding per subject.** When several contracts disagree with the code about the same key, field or endpoint, list them all in one finding and take the tier of the strongest disagreeing contract: declarative (Confirmed Drift) beats prose (Stale Documentation).
- **No evidence is not alignment.** A name found nowhere is Unverified with the places you couldn't search, never Aligned.
- **A comment is a claim, not evidence.** "This is provisioned by the platform team" in a code comment doesn't make a phantom Aligned. Look for the provisioning. If you can't find it, the finding stands and the comment goes under "Also noticed".

## What each scanner check means

`scripts/drift_scan.py` reports candidates with a `provisional_tier` worked out mechanically from the rules above. It can't tell whether a code path is live, whether a fallback is intended, or whether a value is injected from outside the repository. Re-derive the tier yourself after reading both sides.

| Check | Kind | Means | Provisional tier | Before you confirm it |
| :-- | :-- | :-- | :-- | :-- |
| `env-declared-not-read` | zombie | A template, manifest, Dockerfile, CI block or doc declares the variable; no code reads it | Confirmed Drift; Stale Documentation if only docs declare it; Unverified if a run-time name could match, the name appears in a file the scanner can't parse, or a library reads it implicitly | Resolve `dynamic_reads`; open `mentioned_in`; check shell entrypoints and the framework's own settings |
| `env-read-not-declared` | phantom | Code reads it; no template, manifest, Dockerfile or CI block declares it | Confirmed Drift; Unverified if the name appears in an unparsed file | Read the fallback: `signal` says whether a missing value is silent. Check `similar_to` for a renamed declaration |
| `env-not-in-deploy` | phantom | The template or docs tell operators to set it, the code reads it, and no deployment manifest sets it | Confirmed Drift; Unverified if an `envFrom` points outside the tree | Production may still inject it (secret store, platform settings). Say so in the runtime effect and name the check |
| `env-default-differs` | behavioural | Docs state a default the code doesn't use | Stale Documentation | Check whether a manifest sets the documented value anyway: then production matches the docs by accident |
| `env-defaults-inconsistent` | behavioural | Two places in the code read the same variable with different defaults | Confirmed Drift | Which services run each read, and which one the docs describe |
| `config-declared-not-read` | zombie | A key in a config file that the code loads is never read | Confirmed Drift; Unverified if a whole section is passed on, the key name appears elsewhere in code, or keys are built at run time | Follow where whole sections go |
| `config-read-not-declared` | phantom | Code reads a key the config files don't define | Confirmed Drift when the file defines the parent section; Unverified when nothing here defines the section | Check environment overlays and remote config |
| `route-declared-not-implemented` | zombie | The spec (and maybe the docs) has an operation no code route matches | Confirmed Drift; Unverified when no routes were recognised at all | `path_exists_with` shows other methods on the same path. Check for routing the scanner can't see (gateways, generated routers) |
| `route-implemented-not-declared` | phantom | A code route is missing from the spec | Confirmed Drift | Internal and operational endpoints are often left out on purpose: say so, and still report unauthenticated ones |
| `doc-route-not-implemented` | zombie | Docs mention an endpoint that neither the code nor the spec has | Stale Documentation | |
| `param-read-not-declared` | phantom | The handler reads a query, body, form or header field the spec doesn't declare for that operation | Confirmed Drift; Unverified for handlers found by pattern | `note` says whether the spec declares it in another location |
| `param-declared-not-read` | zombie | The spec declares a field the handler never reads | Confirmed Drift; Unverified when the handler passes the whole body on or calls a validator | Follow the body into the model or service it is passed to |
| `param-default-differs` | behavioural | The spec's default differs from the handler's | Confirmed Drift | Tests often encode one side: see [Which side is right?](#which-side-is-right) |
| `constraint-not-checked` | behavioural | The spec declares required, a bound, a length or an enum, and no check was found in the handler | Unenforced Constraint; Unverified when the handler calls a validator | Heuristic: read the handler, the model and any middleware. A docstring that states the limit is not a check |
| `length-differs` | behavioural | The spec allows longer values than the database column holds | Confirmed Drift | Valid requests fail at the database, usually as a 500 |
| `enum-differs` | behavioural | The spec and a database `CHECK` or enum type allow different values | Confirmed Drift | `only_in_database` values can be stored and returned to clients that don't expect them |
| `sql-table-not-declared` | phantom | A query names a table no migration creates | Confirmed Drift if a migration dropped or renamed it; otherwise Unverified | Another repository, a warehouse load or a manual change may own it: check the live database |
| `sql-column-not-declared` | phantom | A query names a column the migrations don't have | Confirmed Drift, with where it was dropped or renamed; Unverified if migrations in an unparsed format exist | Whether that migration has run in production is a separate, runtime question |
| `sql-insert-omits-required` | behavioural | An `INSERT` leaves out a `NOT NULL` column with no default | Confirmed Drift | Triggers or generated columns may fill it |

Things the scanner never checks, so you do them by hand when they matter: GraphQL schemas against resolvers, response bodies against response schemas, authentication requirements against middleware, docstring and comment claims (ordering, limits, units), feature-flag services, and migrations in non-SQL formats (Alembic, Django, Rails, Prisma, Liquibase). Its `coverage.not_checked` lists what it skipped.

## Verifying a candidate

For every candidate you keep:

1. **Open both lines.** Read the contract line and the code line the scanner cites, not just the file names.
2. **Is the code path live?** Is the module imported, the route registered, the function called? Dead code with a drift is a different, smaller finding.
3. **What wins at run time?** Work out the precedence: code default < config file < environment file < manifest < platform or secret store. A manifest value can hide a stale code default, and the reverse.
4. **Is the access dynamic?** Resolve names built at run time by reading where the variable part comes from.
5. **Try to disprove it** before keeping anything rated HIGH or above: look for a second definition, a middleware check, a validator, a generated client, an alias.

## Risk

Risk is how much harm the drift does to someone who trusts the contract. Rate it only after verification. An Aligned item has no risk ("none").

**Impact**

| Impact | Means |
| :-- | :-- |
| **severe** | A security or safety control is off or weaker than declared (signature checks skipped, rate limit ignored, auth not enforced); money, personal data or legal obligations are mishandled; data is lost or corrupted |
| **major** | A declared feature, endpoint or setting doesn't work as documented for clients or operators; requests or deploys fail; wrong data reaches users or other systems |
| **moderate** | Behaviour differs within safe bounds; people waste time or tune the wrong setting |
| **minor** | Wording only, or a dead declaration nobody sets and nothing reads |

**Detection**: **loud** means it fails visibly and soon (start-up crash, 4xx or 5xx, failing test). **Silent** means the system carries on: a default is used, a setting is ignored, input that breaks the contract is accepted.

| | loud | silent |
| :-- | :-- | :-- |
| **severe** | HIGH | CRITICAL |
| **major** | MEDIUM | HIGH |
| **moderate** | LOW | MEDIUM |
| **minor** | LOW | LOW |

For an Unverified finding, give the risk it would have if confirmed, written as "if confirmed: HIGH", and leave it out of the headline. The overall risk is the highest risk among findings that are not Unverified.

## Confidence and coverage

**Confidence** belongs to each finding's runtime effect:

| Confidence | Means |
| :-- | :-- |
| **High** | Both sides read at the cited lines, the path is live, and nothing outside what you read can change the outcome |
| **Medium** | One stated assumption, such as "if migration 003 has run in production" or "if nothing injects the variable outside the repository" |
| **Low** | Inferred from naming or indirect evidence only |

**Coverage** belongs to the audit. List the contract sources that matter for the question (code, spec, env template, manifests, migrations, docs, tests, live database, runtime environment, CI variables, wiki) and mark each compared, partly compared, unreachable or not relevant. Report it as a count, such as "6 of 9 relevant sources compared".

| Coverage | Means |
| :-- | :-- |
| **Full** | Every relevant source was compared |
| **Partial** | Some relevant source was partly compared or unreachable |
| **Thin** | The code itself wasn't fully read, or the main contract the user asked about was unreachable |

With partial or thin coverage, "no drift found" means "no drift found in what was compared". Say which sources that excludes.

## Which side is right?

The audit says where they disagree and which side runs. Which side should change is the owner's decision, so don't present a guess as the answer. Give the evidence on each side:

- **Tests** encode what someone expected. If the tests side with the code, the spec is probably stale. If they side with the spec, the code probably regressed.
- **History**: `git log -1 --format='%h %ad %s' -- <file>` on each side shows which changed last. For why it changed, hand over to decision-archaeologist.
- **Consumers**: a generated client, a partner integration or a runbook that relies on the contract raises the cost of changing the contract. Before either side changes, hand over to blast-radius-checker.
