# Silent fallbacks, dynamic reads and where contracts live

Contents: [Silent and loud reads](#silent-and-loud-reads-by-language) · [Request fields](#request-fields) · [Reads a text search misses](#reads-a-text-search-misses) · [What wins at run time](#what-wins-at-run-time) · [Where contracts live](#where-contracts-live)

A phantom contract matters most when a missing value is **silent**: the code carries on with a default, `None` or an empty string, and nobody learns that the setting they changed is not the one being read. Read the line that handles the value. The scanner reports this as `fallback` and `signal`.

## Silent and loud reads by language

| Language | Silent (default or empty when missing) | Loud (fails when missing) |
| :-- | :-- | :-- |
| Python | `os.getenv("X", "d")`, `os.getenv("X")` (None), `os.environ.get("X", d)`, `os.getenv("X") or "d"`, `os.environ.setdefault(...)`, `"X" in os.environ`, `os.environ["X"]` inside `try/except KeyError`, pydantic `BaseSettings` fields with a default, `config("X", default=d)` (python-decouple), `env.int("X", 5)` (environs) | `os.environ["X"]`, pydantic fields without a default (fails at start-up), `config("X")` (decouple), `env.str("X")` (environs) |
| JavaScript, TypeScript | `process.env.X ?? "d"`, `process.env.X \|\| "d"` (also replaces `""` and `"0"`), `process.env.X` alone (undefined), `const { X = "d" } = process.env`, `import.meta.env.X`, `Number(process.env.X)` (NaN when missing) | Explicit checks such as `if (!process.env.X) throw`, schema validators (zod, envalid, convict) at start-up. A TypeScript `!` is not a check. |
| Go | `os.Getenv("X")` (empty string; usually followed by `if v == "" { v = "d" }`), `viper.GetString("a.b")` (zero value), `viper.SetDefault` | `os.LookupEnv` followed by an explicit failure, `log.Fatal` on empty |
| Ruby | `ENV["X"]` (nil), `ENV["X"] \|\| "d"`, `ENV.fetch("X", "d")`, `ENV.fetch("X") { "d" }` | `ENV.fetch("X")` |
| Java, Kotlin | `System.getenv("X")` (null), `Optional.ofNullable(...).orElse("d")`, Kotlin `?: "d"`, Spring `@Value("${a.b:d}")`, `env.getProperty("a.b", "d")` | Spring `@Value("${a.b}")` (fails at start-up), `@ConfigurationProperties` with `@Validated` and `@NotNull` |
| C# | `Environment.GetEnvironmentVariable("X") ?? "d"`, `Configuration["A:B"]` (null), `GetValue<int>("A:B", 5)` | `GetRequiredSection`, options validation with `ValidateOnStart` |
| PHP | `getenv('X')` (false), `env('X', d)` (Laravel), `config('a.b', d)` | Explicit checks |
| Rust | `env::var("X").unwrap_or(...)`, `.unwrap_or_default()`, `.ok()`, `option_env!("X")` | `env::var("X").unwrap()`, `.expect(...)`, `?`, `env!("X")` (fails the build) |
| Shell, Compose, Helm | `${X:-d}`, `${X-d}`, `$X` (empty), Helm `{{ .Values.x \| default "d" }}` | `${X:?message}`, Helm `required` |
| SQL | `COALESCE(col, 0)`, `IFNULL`, `NVL`, `ISNULL`, a column `DEFAULT` | `NOT NULL` without a default |
| Config libraries | `dict.get(key, default)`, `configparser` `fallback=`, node-config `config.has()` checks, `nconf.get` (undefined) | node-config `config.get()` (throws on missing), `configparser` `get()` without `fallback` |

A silent default is not automatically wrong. It becomes a finding when a contract tells someone a different story: the template names another variable, the docs state another default, or the deployment doesn't set a value the template says operators must set.

Watch for **fallbacks that switch a control off**. `if secret: verify(request, secret)` with a default of `""` means an empty or missing secret disables verification without an error. The same goes for an empty allow-list that means "allow all", a rate limit of 0 that means "unlimited", and TLS verification read from a variable that defaults to false. These are severe when silent.

## Request fields

| Framework | Silent | Loud or enforced |
| :-- | :-- | :-- |
| Flask | `request.args.get("x", d)`, `request.get_json().get("x")`, `request.args.get("x", type=int)` (None on a bad value) | `request.json["x"]` (KeyError, a 500 rather than a 400), explicit `abort(400)` |
| Django, DRF | `request.GET.get("x", d)`, `request.data.get("x")` | Serializer fields with `required=True` and validators |
| FastAPI | Parameters with a default | Typed parameters, `Query(..., le=100)`, pydantic `Field(max_length=64)`: the framework enforces these, so they count as checks |
| Express, Koa | `req.query.x ?? d`, `req.body.x` (undefined), destructuring with a default | Validation middleware (joi, zod, express-validator, celebrate) |
| Spring | `@RequestParam(defaultValue = "20")`, `required = false` | `@RequestParam` (required by default), `@Valid` with constraint annotations |

An OpenAPI `default` is a promise about what the server does when the field is missing. A different default in the handler is behavioural drift even though both sides "have a default".

## Reads a text search misses

| Pattern | Example | What to do |
| :-- | :-- | :-- |
| Name built at run time | `process.env[\`FEATURE_${flag.toUpperCase()}\`]`, `os.getenv(f"{PREFIX}_URL")`, `getattr(settings, name)` | Find where the variable part comes from (a list of flags, an enum, a loop) and expand it. Only the values that are really used are read: a flag in the list that nothing passes in is still dead. |
| Everything loaded at once | `envFrom` with a ConfigMap, Compose `env_file`, `dotenv.config()`, `os.environ.copy()` passed to a subprocess, `**os.environ` | Loading a key is not reading it. The key is read only where code asks for its name. |
| A whole section passed on | `init_cache(CONFIG["cache"])`, `new Client(config.get("http"))` | Follow the section into the function that receives it |
| Framework settings | Django `settings.X`, Flask `app.config["X"]` filled by `from_prefixed_env()`, Spring relaxed binding (`MY_APP_TIMEOUT` binds to `my-app.timeout`), ASP.NET (`A__B` binds to `A:B`) | Map the names through the framework's rules before calling a key dead or missing |
| Read by a library, not the code | `AWS_REGION`, `OTEL_*`, `SENTRY_DSN`, `PGHOST`, `HTTP_PROXY`, `WEB_CONCURRENCY` | Not a zombie: name the library |
| Read outside the application | Entrypoint scripts, Makefiles, Terraform, CI pipelines, a sidecar | Search those files too. The scanner's `mentioned_in` lists the ones it found. |

## What wins at run time

Lowest to highest. The value that runs is the highest one that is set.

| Stack | Order |
| :-- | :-- |
| Containers | Image `ENV` < Compose `environment` / `env_file` or Kubernetes `envFrom` < Kubernetes `env` (later entries override earlier ones) < values injected at run time (secret store agents, platform settings) |
| Python apps | Code default < `.env` loaded by python-dotenv (it doesn't override existing variables by default) < the process environment |
| Node apps | Code default < `.env` via dotenv (doesn't override) < the process environment; node-config: `default` < `{NODE_ENV}` < `local` < `custom-environment-variables` |
| Spring | `application.yml` < profile files < environment variables < command-line arguments |
| ASP.NET Core | `appsettings.json` < `appsettings.{Environment}.json` < user secrets < environment variables < command line |
| Helm | Chart `values.yaml` < `-f` files < `--set` |

So a code default only matters where nothing above it sets the value. Check each environment the user cares about (local, staging, production) separately.

## Where contracts live

| Contract | Usual places |
| :-- | :-- |
| Environment variables | `.env.example`, `.env.sample`, `.env.template`, `Dockerfile` `ENV`, `docker-compose*.yml`, Kubernetes manifests, Helm `values*.yaml`, CI workflow `env:` blocks, README and docs tables |
| Config keys | `config/*.{json,yaml,toml,ini}`, `application*.yml` or `.properties`, `appsettings*.json`, node-config `config/` folders |
| HTTP API | `openapi.yaml` or `.json`, `swagger.json`, generated client packages, contract tests (Pact), API docs pages |
| GraphQL | `schema.graphql`, SDL in code, introspection snapshots |
| Database | SQL migrations, ORM models, `schema.prisma`, Alembic, Django or Rails migrations, `schema.rb`, `structure.sql`, data dictionaries |
| Behaviour | Docstrings, comments, README sections, runbooks, tests, ADRs, wiki pages |
