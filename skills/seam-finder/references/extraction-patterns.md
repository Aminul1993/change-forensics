# Minimal extractions and characterization tests

Contents: [Characterization tests](#characterization-tests) · [Choosing an extraction](#choosing-an-extraction) · [The extractions](#the-extractions) · [Order of work](#order-of-work)

These are recommendations for the user. The skill describes them; it never applies them or writes the tests.

## Characterization tests

A characterization test records what the code does today and fails if that changes. It doesn't say the behaviour is right.

1. **Pick the narrowest boundary that contains the behaviour about to change.** Narrow means few inputs and few effects to intercept. Containing the behaviour matters more: a perfectly isolated helper that the code under change doesn't call proves nothing.
2. **Decide what to sense.** The return value, plus what reaches each effect: the arguments passed to a fake gateway, the rows a fake repository received, the message a fake mailer was given, the file contents written. These are the sensing points.
3. **Pin every source of nondeterminism** before recording anything: the clock, random and UUID generation, environment variables, iteration order, time zone and locale.
4. **Record, don't predict.** Run the code with representative inputs and write down what it actually produced. Include the edge cases you can find in the branches: the first and last day of a month, zero and negative amounts, empty collections, the error paths. Keep outputs that look wrong, and mark them as current behaviour.
5. **Golden master for wide outputs.** When the output is large (a rendered document, a report, a batch of records), store it as an approved snapshot and compare against it (approval testing).
6. **Prefer fakes to mocks that assert call order**, unless the order is the behaviour. Characterization tests should survive refactoring of internals.
7. **Check the tests can fail.** Change an input or a constant on a scratch copy and confirm a test notices. A characterization test that can't fail isn't one.

## Choosing an extraction

Choose the smallest change that turns a Tangled site into a Clean or Preprocessing one, without changing behaviour. Each of these keeps every existing caller working, because the old behaviour stays as the default.

| Site or blocker | First choice | Alternatives |
| :-- | :-- | :-- |
| Clock via `datetime.now()` | Parameterize Method with a clock parameter | Wrap the call in a module-level function and patch that |
| Object built inside the function (concrete instantiation) | Parameterize Method | Extract and Override; Extract Factory Method |
| Object built in the constructor | Parameterize Constructor | Extract and Override Factory Method |
| Constructor does I/O | Parameterize Constructor, then move the I/O to a method called after construction | Lazy initialisation |
| Hard-wired singleton | Introduce Static Setter | Pass the instance in; Parameterize Method |
| Hidden static call | Extract and Override (Subclass and Override Method) | Move the call behind an injected collaborator |
| Module-level instance built at import | Lazy getter (`get_conn()`), then Parameterize Method | Introduce Static Setter |
| Global state write | Pass the state in and return the new state | Encapsulate Global References in a small object |
| Go package function (`time.Now`, `http.Get`) | Package-level function variable (`var now = time.Now`), or an interface field | Extract Interface |
| Java static call | Inject a collaborator (`java.time.Clock`, `Supplier<T>`, `DataSource`) | Extract and Override |
| Decision logic mixed with I/O | Extract a pure function (Extract Method) | Sprout Method for new logic |
| Opaque dispatch | Characterize at the dispatch boundary with recorded real inputs | Extract the registry so tests can supply entries |

## The extractions

**Parameterize Method.** Add a parameter for the dependency, with the current dependency as the default.

```python
def generate_monthly_invoices(billing_day, now=datetime.now, gateway=None):
    gateway = gateway or PaymentGateway.instance()
    today = now()
```

Risk: low. Existing callers are unchanged. In Java, add an overload that takes the dependency and have the old signature delegate to it.

**Parameterize Constructor.** Same idea for a field the constructor builds.

```python
class PaymentGateway:
    def __init__(self, session=None):
        self._session = session or requests.Session()
```

Risk: low. Watch for subclasses that call `super().__init__()` with positional arguments.

**Extract and Override (Subclass and Override Method).** Move the troublesome call into its own method; in the test, subclass and override that method.

```python
class InvoiceRun:
    def charge(self, customer_id, cents, number):          # extracted
        return PaymentGateway.instance().charge(customer_id, cents, number)
```

Risk: low, if the method is only moved. Not possible on `final` classes (Java) or plain functions; use Parameterize Method there.

**Introduce Static Setter.** Give the singleton a way for tests to replace and reset the instance.

```python
class PaymentGateway:
    @classmethod
    def set_instance(cls, instance):   # for tests
        cls._instance = instance
```

Risk: low, but it is global state: reset it in test teardown. Prefer passing the instance in once the tests exist.

**Lazy getter for import-time work.** Replace `_conn = psycopg2.connect(...)` with a function that connects on first use.

```python
_conn = None

def get_conn():
    global _conn
    if _conn is None:
        _conn = psycopg2.connect(settings.DB_URL)
    return _conn
```

Risk: low to medium: the first query now pays the connection cost, and connection errors appear later. Note it for the owner.

**Extract a pure function.** Move the decision logic (pricing, proration, eligibility) into a function that takes values and returns values. Characterize the original function first, then extract, then characterize the new function directly.

Risk: medium if done before characterization; low after.

**Sprout Method / Sprout Class.** When adding new behaviour to tangled code, write it as a new, tested function and call it from the old code, instead of editing the tangle.

**Extract Interface (Go, Java, TypeScript).** Define a small interface for just the calls the code makes, at the place where it is used, and depend on that.

**Encapsulate Global References.** Gather global variables a function reads and writes into a small object passed in. Use when several functions share the same globals.

## Order of work

1. Characterize the pure functions that the code under change really calls (no seams needed).
2. Make the modules importable in a test: set what import-time reads need; extract import-time connections.
3. Characterize the target through the seams that exist (Clean and Preprocessing), with every nondeterministic source pinned.
4. Make one minimal extraction at a time for the Tangled sites still in the way, smallest and safest first (clock, construction, singletons, statics, globals), re-running the characterization tests after each.
5. Make the behaviour change, with the characterization tests updated only where the change is intended.
6. For Opaque dispatch, record real inputs at the boundary and characterize that; say clearly that isolation isn't guaranteed.
