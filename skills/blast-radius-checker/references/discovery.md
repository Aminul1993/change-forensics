# Finding the consumers

Contents: [Search keys](#search-keys) · [Where to look](#where-to-look) · [References a text search misses](#references-a-text-search-misses) · [Reading each system safely](#reading-each-system-safely) · [Owners](#owners)

## Search keys

Names change shape at every boundary. Search one case-insensitive pattern that covers all the forms, instead of one search per form:

`customer[-_. ]?email` matches `customer_email`, `customerEmail`, `CustomerEmail`, `customer-email`, `CUSTOMER_EMAIL` and "Customer Email".

- **Common names** (`status`, `type`, `total`) match everything. Find the files that mention the parent (table, model, endpoint, topic) first, then search for the field inside those files only.
- **Aliases**: whenever a consumer renames the value (`amount_cents AS revenue`), the new name becomes a search key for the next hop.
- **Begin with a list of files**, not lines. Skip vendored code, build output and lock files. Open a file only to confirm how it uses the target, and don't search again for something you already have.

## Where to look

| Target | Direct consumers | How the change travels further |
| :-- | :-- | :-- |
| Column, table, view | ORM models, raw SQL, migrations, views, procedures, triggers, foreign keys, indexes, ETL sources | Serializers, views built on views, `SELECT *`, change-data-capture streams |
| API endpoint or field (REST, GraphQL) | Frontend and mobile clients, other services, generated clients, gateway rules, contract tests | Clients that store the value or re-publish it; mobile versions already installed |
| Event or topic | Consumer code, stream jobs, sink connectors, schema registry, dead-letter handling | Consumers that write to a database or emit another event |
| Environment variable, config, flag | Settings modules, Dockerfiles, compose files, manifests, Helm values, CI variables, start scripts; shared config loaded wholesale (`envFrom`, `.env` files) | Anything calling the service whose behaviour changes |
| Secret in a vault or secret manager | The vault's access or audit log (who read it recently), sync rules that copy it into the environment under another name, CI secrets | Services that read it only at start-up, so they fail at the next restart, not at deletion |
| Permission, role, token, scope | Service accounts, policy files, CI credentials, dashboard connections, scheduled exports | Jobs that fail on next run or next token refresh, not at deploy |
| Shared library or base image | Manifests and lock files across repos, version ranges that pick it up automatically | Packages that depend on it and pin an older version |
| Job, DAG, pipeline | Downstream tasks and sensors, files or tables it writes, alerts watching it | Reports that read the output on a fixed schedule |
| Spreadsheet, document | Formulas in other tabs, `IMPORTRANGE` or external links, named ranges, pivots, macros, sync tools, importers reading by position | People who copy figures into decks and emails |
| Infrastructure (host, port, DNS, bucket, queue) | Connection strings, firewall rules, health checks, monitoring | Partners with the address hard-coded or allow-listed |

## References a text search misses

Check for these whenever the target's parent is in use. Each one means consumers may exist without naming the target.

| Pattern | Examples | What to do |
| :-- | :-- | :-- |
| Everything is selected or exposed | `SELECT *`, `fields = "__all__"`, `to_dict()`, object spread, reflection-based mappers | Treat the target as exposed. The next hop is whoever reads that output. Label it inferred. |
| The name is built at run time | `getattr(obj, f"{kind}_amount")`, SQL built from strings, templated table names | Search for the fragments (`_amount`), then read where the variable part comes from |
| Reading by position | `VLOOKUP(..., 5)`, `row[4]`, CSV without headers, `INSERT` without a column list, `UNION` | Adding, removing or reordering breaks these, even when the change is "additive" |
| Subscribing by wildcard | Topic patterns, event bus rules, `before_request` hooks, database triggers on the whole row | Include the subscriber |
| Wiring lives in data | Field mappings, report definitions or webhook targets stored in database tables or an admin screen | Name it as a gap unless you can read that table |
| Consumers outside the company | Public API users, partner webhooks, installed mobile apps | Cannot be scanned. Suggest access logs or the API gateway as evidence. |

## Reading each system safely

These rows describe the products. They don't promise that this session has a connector for them, or that a connector exposes every feature. Use only operations the available tool really offers.

| System | What shows dependencies | Careful |
| :-- | :-- | :-- |
| Git hosts (GitHub, GitLab, Azure DevOps) | Code search across the organisation, open PRs touching the same thing, CODEOWNERS | Search often covers only the default branch. Check release branches if they matter. |
| PostgreSQL | `pg_depend` joined to `pg_rewrite` for views, `pg_proc.prosrc` for function text, `pg_trigger`, `pg_stat_statements` for real queries | Function bodies are plain text, so `pg_depend` does not list most of what they use |
| MySQL | `information_schema`: `VIEWS`, `ROUTINES`, `TRIGGERS`, `KEY_COLUMN_USAGE` | Definitions come back empty or NULL without privileges. That is a gap, not a "no". |
| SQL Server | `sys.sql_expression_dependencies`, `sys.dm_sql_referencing_entities` | Dynamic SQL is not tracked |
| Snowflake | `ACCOUNT_USAGE.OBJECT_DEPENDENCIES`, `ACCESS_HISTORY` | Both lag behind by hours; `ACCESS_HISTORY` depends on edition |
| BigQuery | `INFORMATION_SCHEMA.JOBS` (`referenced_tables`, query text) | Queries are billed, and history is limited to about six months |
| dbt | An existing `target/manifest.json`: `child_map`, exposures, owners | It may be out of date. Don't run `dbt run`, `build` or `test`. |
| Airflow | DAG files, schedules, sensors, datasets | Read the files; don't import or trigger DAGs |
| Kafka | Consumer group descriptions, schema registry subjects and compatibility setting | Never consume with a real group ID: it moves that group's offsets. Groups idle for a long time may no longer be listed. |
| Vaults and secret managers | Access or audit logs, secret metadata and versions | Read metadata and logs only. Never read or print secret values. Deletion is often soft at first, so check the recovery window. |
| Kubernetes | Deployments, ConfigMaps, CronJobs, and Secret names only | Don't print Secret values |
| Power BI, Looker, Tableau, Metabase | Lineage view, dataset or model queries, refresh schedule, view counts | Personal workspaces are usually hidden |
| SharePoint, Drive, Excel, Sheets | Links between workbooks, formulas, version history, who opened it recently | Local copies and email attachments can't be seen |
| Jira, Teams, Slack, Confluence, Notion | Runbooks, recurring tickets, export or report names | Summarise private messages instead of quoting them |

**Commands that look read-only but aren't:** `EXPLAIN ANALYZE` (it executes the statement), `terraform plan` (it can lock state and print secrets), framework management commands (they import and start the application), and large scans on a production database. Prefer catalog queries, and put a limit on anything that reads rows.

## Owners

Use the first source that answers, and say which one it was: CODEOWNERS or a service catalogue, then `owner` metadata in dbt, the DAG or the dashboard, then the runbook. Recent committers come last and are only inferred: the person who last edited a file may not own it. If nothing answers, write "owner unknown". An unowned consumer of a risky change is worth pointing out in itself.
