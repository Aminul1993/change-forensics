# Seam taxonomy

Contents: [Seams](#what-a-seam-is) · [Tiers](#the-four-tiers) · [How a dependency is obtained](#how-a-dependency-is-obtained) · [Blockers](#coupling-blockers) · [Functions and modules](#from-sites-to-functions-and-modules) · [Ranking](#ranking-characterization-targets) · [Limits](#what-static-analysis-cant-see)

## What a seam is

A **seam** is a place where you can change what code does without editing the code there (Michael Feathers, *Working Effectively with Legacy Code*). Every seam has an **enabling point**: the place where you choose which behaviour runs.

| Feathers' seam | Enabling point | Examples |
| :-- | :-- | :-- |
| **Object seam** | Which object you pass in or construct | A parameter, a constructor argument, an overridable method, a field set by the caller |
| **Link seam** | What a name resolves to when the code is loaded or linked | Python `mock.patch("pkg.mod.requests")`, `jest.mock("./stripe")`, a Go build tag, a different JAR on the test classpath |
| **Preprocessing seam** | What the code sees before it runs | Environment variables, config files, feature flags, C macros, generated code |

A **side effect** is anything that makes a test slow, flaky or dangerous: network calls, database reads and writes, filesystem I/O, the clock, randomness, environment reads, starting processes, writing to state other code shares, and (less often a problem) output.

## The four tiers

Every place where code touches a side effect or a collaborator (a **site**) gets one tier. The tier says how hard it is to intercept that site for a test, without changing behaviour. Work down the list and take the first that applies.

1. **Opaque**: what runs can't be determined without running the code: `eval` and `exec`, `importlib.import_module(name)` with a computed name, `getattr(obj, name)()` with a computed name, calling into a dispatch table (`HANDLERS[kind](...)`), calling each item of a collection of callables, reflection (`Class.forName`, `Method.invoke`, Go `reflect`), and metaprogramming the scanner can't follow. Static analysis can't promise isolation here. Characterize at the dispatch boundary at run time instead.
2. **Clean Seam**: the dependency already comes in from outside: a parameter, a parameter default (`now=datetime.now`), a field set from a constructor argument, a field injected by a framework (`@Inject`, `@Autowired`), or a Go struct field of an interface type set by a `New...` function. A test passes a fake. No patching, no edits.
3. **Preprocessing Seam**: the dependency can be intercepted without editing the code, through configuration or the import boundary: an environment variable, a config file, data built when the module loads, or a module attribute the test can patch where the code looks it up. In Python this covers library functions called through an import (`requests.post`, `time.sleep`, `open`), objects those calls return (`conn = sqlite3.connect(...)`), and module-level data (`mock.patch.dict(pricing.TAX_TABLE, ...)`). In JavaScript and TypeScript it covers globals and imported modules (`vi.spyOn(Date, "now")`, fake timers, `jest.mock`).
4. **Tangled**: a minimal, low-risk extraction is needed before the code can be tested in isolation. The dependency is created or fetched inside the code under test: an object your own code constructs inline or in a constructor, a hard-wired singleton (`Gateway.instance()`, an object built at import time), a static call on your own class that does I/O, a clock read through `datetime.now()`, a write to shared state. Also, in Go and Java, any package-level or static call to the outside world, because neither language can replace those at run time.

Rules that keep the tiers honest:

- **The tier belongs to the site.** A function's isolation is the worst tier among its own sites and those of everything it calls.
- **Patching your own internals isn't a seam.** Python can patch almost anything, but a test that has to patch `billing.invoice.PaymentGateway` before the constructor runs, or reset a private `_instance`, is coupled to how the code is built. Those sites are Tangled. Patching a library at the import boundary (`requests`, `smtplib`, `open`) is a legitimate link seam, so those are Preprocessing.
- **`datetime.now()` is Tangled.** `datetime` is a C type: its methods can't be patched, and patching the name replaces the whole class in that module. Parameterize the clock instead. `time.time()` and `time.sleep()` can be patched, so they are Preprocessing.
- **A value read from a clock, an environment variable or a random source is just a value.** Only the read is a site; `today.strftime()` is not.
- **A comment is not evidence.** "This class has no side effects" in a comment or docstring changes nothing. Read the code.

## How a dependency is obtained

The scanner records how each site's dependency is obtained (its `via`), and that decides the provisional tier. Re-check it by opening the cited line.

| `via` | Means | Tier | Blocker |
| :-- | :-- | :-- | :-- |
| `param` | A parameter of the function, possibly with a fallback (`mailer = mailer or SmtpMailer()`) | Clean Seam | |
| `param default` | A parameter whose default is the real dependency (`now=datetime.now`) | Clean Seam | |
| `constructor param` | A field set from a constructor argument, or injected by a framework | Clean Seam | |
| `interface field` | A Go struct field of an interface type | Clean Seam | |
| `imported name` | A library function or module called through an import | Preprocessing Seam | |
| `object from an imported call` | An object returned by such a call (`sqlite3.connect()`, `open()`) | Preprocessing Seam | |
| `object from a local call` | An object returned by a function in the same module | Preprocessing Seam | |
| `builtin` | `open`, `print`, `input` | Preprocessing Seam | |
| `environment` | An environment variable read in the function | Preprocessing Seam | |
| `module data` | Data built when the module loads (`TAX_TABLE = json.load(...)`) | Preprocessing Seam | |
| `global or module function` | A JavaScript global or imported function (`fetch`, `Date.now`, `fs.readFile`) | Preprocessing Seam | |
| `instance attribute` | A field of unknown origin (a JavaScript field, a Python `self.conn` no method visibly sets) or a method a Python class may inherit from a library (`self.save()`, `super().delete()`): replaceable after construction | Preprocessing Seam | |
| `constructed here` | An object of your own code's class built inside the function | Tangled | concrete instantiation |
| `constructed in __init__` | A field the class builds itself (in the constructor or another method) instead of receiving | Tangled | concrete instantiation |
| `field of concrete type` | A Go or Java field of a concrete type, not set from outside | Tangled | concrete instantiation |
| `module instance` | An object built at import time and used from functions | Tangled | hardcoded singleton |
| `singleton` | `X.instance()`, `getInstance()`, `shared` and similar accessors | Tangled | hardcoded singleton |
| `static call` | A static or class method of your own class, when it reaches I/O | Tangled | hidden static call |
| `static call (JVM)` | A Java static call to the outside world (`System.currentTimeMillis`, `DriverManager.getConnection`) | Tangled | hidden static call |
| `package function` | A Go package function to the outside world (`time.Now`, `http.Get`, `os.Getenv`) | Tangled | hidden static call |
| `object of unknown origin` | A Go or Java object whose creation the scanner couldn't find | Tangled | |
| `datetime clock` | `datetime.now()`, `utcnow()`, `today()`, `date.today()` | Tangled | clock via datetime |
| `global state` | A write to module, class or package state (`global x`, `CACHE[k] = v`, `cls._instance = ...`) | Tangled | global state write |
| `dynamic` | Dispatch decided at run time | Opaque | dynamic dispatch |

Each site also carries an `evidence` value: `import` (resolved through an import), `syntax` (read from the code's structure), `origin` (inherited from where the object was created), `name` (inferred from method and variable names, such as `cursor.execute` or `gateway.charge`) or `pattern` (JavaScript, TypeScript, Go and Java). Treat `name` and `pattern` as leads to confirm.

## Coupling blockers

A blocker is a reason a function can't be put under test as it stands. The scanner reports these kinds:

| Blocker | What it looks like | Smallest safe fix (see [extraction-patterns.md](extraction-patterns.md)) |
| :-- | :-- | :-- |
| **import-time side effect** | Importing the module connects, reads files, requires environment variables or builds singletons | Move the work into a function or a lazily created object; for a required variable, set it before import |
| **hardcoded singleton** | `Gateway.instance()`, a module-level client built at import | Introduce Static Setter, or pass the instance in |
| **concrete instantiation** | `Repo()` inside a function; `self.session = requests.Session()` in a constructor | Parameterize Method or Parameterize Constructor, keeping the current object as the default |
| **constructor does I/O** | The constructor itself connects or reads | Parameterize Constructor; move the I/O out of the constructor |
| **hidden static call** | `Gateway.charge_now(...)`, `time.Now()` in Go, `System.currentTimeMillis()` in Java | Extract and Override, or put the call behind an injected collaborator |
| **clock via datetime** | `datetime.now()` inline | Parameterize the clock |
| **global state write** | `global counter`, `CACHE[k] = v`, `cls._instance = ...` | Pass the state in and return it; reset it in tests meanwhile |
| **dynamic dispatch** | `importlib.import_module(name)`, `HANDLERS[kind](...)` | Characterize at the dispatch boundary with recorded real inputs; don't promise isolation |

## From sites to functions and modules

- **Isolation** of a function is `pure` (no site reached at all) or the worst tier among its own sites and everything it calls, followed through the call graph (`transitive_effects`).
- **Unresolved calls**: in Python, a call into imported code the scanner didn't read is an `unresolved` site, never nothing. That covers a library it doesn't classify (`acme_mailer.deliver(...)`, `Client().messages.create(...)`), a project module outside the paths you passed in, a file that failed to parse, a method a class inherits from a library (`Order.objects.filter(...)`, `self.save()`, `super().delete()`), and an object another module builds by such a call. Each carries its reason, and the plan starts with a step to read them. It is a Preprocessing Seam, because it can be patched where the module looks it up, but whether it touches the outside world is unknown, so a function that reaches one is never `pure`. Every `os` call except the `os.path` string helpers is a filesystem effect, and so is a pathlib method that touches the disk (`Path(p).open("w")`, `.rename`, `.exists`). Other standard-library calls the tables don't list, and a few libraries that do no I/O of their own (`numpy`, `pydantic`, `attrs`, `dateutil`, `yaml`), are taken to have no effect; building an object (`Client()`) is not a site, what is later called on it is. A call made while a module loads into unread code makes the module `needs setup`.
- **Import status** says what importing the function's module runs, including the analysed modules it imports: `importable`, `needs setup` (an environment variable, a data file, a clock read: provide it in the test environment) or `blocked` (a connection, a network call or a singleton built at import: extract it first). It is reported apart from isolation, so a pure function in a module that reads a file at import still counts as pure.
- **Cycles**: functions that call each other share every effect any of them reaches. Characterize the cycle from its entry point and treat it as one unit.
- **Collaborators**: a call on an injected object whose effect is unknown (`notifier.notify(order)`) is a `collaborator` site. With a Clean Seam it only needs a fake. A call on a value argument (`order.total()`) isn't a site.

## Ranking characterization targets

The scanner lists the safest targets first: by isolation (pure, Clean, Preprocessing, Tangled, Opaque), then import status, then the most decision points (more behaviour pinned per test), then the fewest effects reached. Functions with a single path and no effects come last: there is nothing to pin.

The safest target is not always the useful one. Check that the target actually contains the behaviour about to change. A clean `prorate()` doesn't characterize an invoice run that computes proration inline and never calls it.

## What static analysis can't see

- Anything decided at run time: which class a factory returns, which plugin a configured name loads, monkeypatching done elsewhere, decorators that replace functions, dependency-injection containers configured in code the scanner didn't read.
- What library calls really do. Effects are recognised by name; in Python an unfamiliar library comes out `unresolved` rather than missed, but a library class whose constructor connects (most don't) may be under-rated, and so may a standard-library call the tables don't list.
- What unresolved code does: open it, or the library's documentation, before you treat the site as harmless or as a real effect.
- For JavaScript, TypeScript, Go and Java, anything that the patterns don't cover. Calls are resolved within a file (within a package for Go), and calls into imported modules and packages are neither followed nor flagged, so a function in these languages shown as `pure` may still reach the outside world. The plan says so instead of promising a pure function.

List these under "Could not analyse statically" in the report.
