# Coupling traps by language

Contents: [Python](#python) · [JavaScript and TypeScript](#javascript-and-typescript) · [Go](#go) · [Java](#java) · [SQL and the database](#sql-and-the-database) · [Everywhere](#everywhere)

Each trap is a way code hides a dependency from a test. Check for the ones in the languages you are analysing before trusting a "pure" or "Clean Seam" label.

## Python

| Trap | Looks like | Why it bites | Seam |
| :-- | :-- | :-- | :-- |
| Work at import time | `_conn = psycopg2.connect(...)` or `CONFIG = load()` at module level; `os.environ["X"]` in a settings module | Importing the module in a test connects, reads or raises before any test code runs | Tangled; extract a lazy getter. A required variable can be set before import. |
| Patching the wrong name | `from requests import post` then patching `requests.post` | The module holds its own reference; patch where it is looked up: `mock.patch("billing.gateway.post")` | Preprocessing, once the right target is used |
| `datetime.now()` | `from datetime import datetime; datetime.now()` | C type: `datetime.now` can't be patched; patching the name replaces the class (breaking `datetime(...)` and `isinstance`) | Tangled: parameterize the clock |
| Default arguments evaluated once | `def f(at=datetime.now())`, `def f(cache={})` | The default is frozen at import; tests see the first value or shared state | Tangled: use `None` and resolve inside |
| Mutable module state | `CACHE = {}` mutated by functions; `global counter` | Tests leak into each other; order-dependent failures | Tangled; `mock.patch.dict` resets it meanwhile |
| Singletons and class attributes | `cls._instance`, `Settings.current` | State survives between tests; patching must reach private attributes | Tangled: Introduce Static Setter |
| Constructors that connect | `self.conn = sqlite3.connect(path)` in `__init__` | Every test of any method constructs the real dependency | Tangled: Parameterize Constructor |
| Decorators with effects | `@app.route`, `@retry`, `@lru_cache`, `@cached_property` | Registration runs at import; caches persist across tests (`cache_clear()`) | Usually Preprocessing; note caches |
| `__getattr__`, metaclasses, `setattr` loops | Attributes created at run time | Static analysis can't see what exists | Opaque |
| Context managers and generators | `with Session() as s:`, `yield` from a fixture | The effect happens in `__enter__`/`__exit__` or on iteration, not at the call | Read `__enter__` |
| `async` code | `await client.get()`, `asyncio.sleep` | Needs an event loop and async fakes (`AsyncMock`) | Same tiers; note the async fakes |

## JavaScript and TypeScript

| Trap | Looks like | Why it bites | Seam |
| :-- | :-- | :-- | :-- |
| Module-scope instances | `const stripe = new StripeClient(process.env.STRIPE_KEY)` | Created when the module is first imported, with whatever env exists then; ES module imports are hoisted above test setup | Tangled; set env in setup files, or mock the module (`vi.mock`, `jest.mock`) |
| Globals | `fetch`, `Date.now()`, `new Date()`, `Math.random()`, `setTimeout` | Shared by everything in the test process | Preprocessing: `vi.spyOn`, fake timers (`vi.useFakeTimers`, `jest.useFakeTimers`), `vi.setSystemTime` |
| `process.env` read at call time vs module time | `const KEY = process.env.KEY` at the top | Changing `process.env` in a test is too late for module-time reads | Preprocessing, if set before import |
| ESM vs CommonJS mocking | `jest.mock` on an ES module; destructured imports | Hoisting and live bindings differ; spies on destructured imports don't take effect | Use the runner's ESM mocking, or inject |
| `this` and class fields | `this.http = new HttpClient()` in a constructor | Same as Python constructors | Tangled: Parameterize Constructor |
| Dynamic `require`/`import()` | `require(pluginName)` | Opaque to static analysis | Opaque |
| Implicit `any` | Untyped collaborators | The scanner can't tell a collaborator from data | Read the call sites |

## Go

| Trap | Looks like | Why it bites | Seam |
| :-- | :-- | :-- | :-- |
| No run-time patching | `time.Now()`, `http.Get(...)`, `os.Getenv(...)` inside functions | There is no monkeypatching; the only seams are the ones in the code | Tangled: an interface field, a function-typed field, or a package-level `var now = time.Now` |
| `init()` functions | `func init() { db = connect() }` | Runs before `TestMain` and every test in the package | Tangled for I/O; environment can be set on the `go test` command line |
| Package-level variables | `var client = &http.Client{}`, `var lastRun time.Time` mutated by functions | Shared across tests in the package; data races in parallel tests | Tangled; same-package tests can reassign them, so note that as a stopgap |
| Concrete struct fields | `db *sql.DB`, `client *http.Client` | Fakes must satisfy a concrete type | `*sql.DB` can be faked with sqlmock; `*http.Client` with a custom `Transport` or `httptest.Server`; otherwise extract an interface |
| Interfaces defined by the producer | Large interfaces exported next to the implementation | Fakes must implement everything | Define a small interface where it is used |
| Goroutines started in constructors | `go s.loop()` in `New...` | Tests leak goroutines and race | Tangled: start explicitly |

## Java

| Trap | Looks like | Why it bites | Seam |
| :-- | :-- | :-- | :-- |
| Static calls | `System.currentTimeMillis()`, `LocalDateTime.now()`, `DriverManager.getConnection(...)`, `UUID.randomUUID()` | Can't be replaced without bytecode tools (`mockStatic` is a last resort) | Tangled: inject a `java.time.Clock`, a `Supplier<UUID>`, a `DataSource` |
| `new` in constructors and methods | `this.repo = new JdbcRepo()` | Hard-wired concrete dependency | Tangled: Parameterize Constructor |
| Singletons | `Gateway.getInstance()` | Global state across tests | Tangled: Introduce Static Setter or inject |
| Static initialisers | `static { conn = connect(); }`, `static final Client C = new Client()` | Run when the class loads, before any test setup | Tangled |
| Framework injection | `@Autowired`/`@Inject` fields | Fine with Spring test or Mockito `@InjectMocks`, but invisible in the constructor | Clean Seam (field injection); constructor injection is clearer |
| Final classes and methods | `final class Gateway` | Can't be subclassed for Extract and Override | Extract Interface instead |
| Reflection and proxies | `Class.forName`, `Method.invoke`, dynamic proxies | Opaque | Opaque |

## SQL and the database

The database is the dependency most often underestimated, because some of its behaviour is not in the application code at all:

- **Triggers, stored procedures and defaults** run inside the database. An `INSERT` that looks simple may update other tables, call functions or fill columns. Read the schema before calling a write "just a save".
- **Sequences, `now()` and random defaults** make inserted rows nondeterministic even when the application passes fixed values.
- **Implicit commits and autocommit**: DDL commits in MySQL and Oracle; some drivers autocommit. Tests that rely on rolling back a transaction can leak data.
- **SQL built from strings** (`"... WHERE id = " + id`) is an effect and an injection risk; it also hides which tables and columns are touched.
- **ORMs** hide queries behind attribute access (`order.customer.name` can query). Treat lazy-loaded relations as database sites.
- **Seams for the database**: a repository or DAO parameter (Clean), a connection factory you can patch (Preprocessing), an in-memory or containerised database for characterization (a real dependency, not a fake: label tests that use it as integration tests).

## Everywhere

- **Time zones and locale**: formatting dates and numbers depends on the machine. Pin `TZ` and locale in characterization tests.
- **Ordering**: iterating sets, dict ordering in old Pythons, `SELECT` without `ORDER BY`, and directory listings can change between runs. Sort before comparing.
- **Floating point and rounding**: characterize the current rounding, including its bugs.
- **Retries and sleeps** make tests slow: intercept the sleep, and count the retries.
- **Logging as output**: if people or tools read the logs, the log lines are behaviour; characterize them too.
