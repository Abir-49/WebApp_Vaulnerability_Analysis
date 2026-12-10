# Initial setup and testing guide

This document describes the first scanner setup in this repository: what was
added, where it lives, how the pieces work together, and how to run it locally.

## Scope of this initial version

The current implementation intentionally does **not** contain an AI layer or
test-selection logic. The execution policy is deterministic:

```text
every discovered endpoint x every registered vulnerability executor
```

This makes the first version useful for validating two things:

1. endpoint discovery finds the expected URLs;
2. each vulnerability executor is actually invoked for each endpoint.

Four vulnerability executors are registered at this stage:

```text
idor
path-traversal
sqli
xss
```

The security-headers check remains available as a reusable baseline executor,
but the default vulnerability run uses the four requested executors above.

## Repository layout

```text
main.py
    CLI entry point. Validates arguments, discovers endpoints, runs executors,
    and logs results.

scanner/__init__.py
    Public exports for the scanner package.

discovery/crawler.py
    Canonical endpoint map builder for HTML links, forms, query parameters,
    cookies, and optional browser-observed requests.

executor/
    One module per requested vulnerability executor, plus shared result types
    and the executor registry.

scanner/runner.py
    Deterministic all-executors-for-all-endpoints execution loop.

static_analysis/semgrep_runner.py
    Runs Semgrep as a subprocess and parses JSON findings.

llm_adapter/local_provider.py
    Discovers locally available Ollama models and exposes a small generation
    adapter. It is not used for test selection yet.

pipeline.py
    Programmatic orchestration of discovery, optional Semgrep, and execution.

tests/test_main.py
    CLI parser tests.

tests/test_scanner.py
    Discovery and Cartesian-product runner tests.

docker-compose.yml
    Optional local Juice Shop target application.

requirements.txt
    Runtime and test dependencies.
```

## How endpoint discovery works

`crawl()` in `discovery/crawler.py` performs a breadth-first traversal:

1. The target URL is normalized and added to a queue.
2. The next URL is requested with `requests`.
3. The URL is recorded as an `Endpoint`.
4. If the response is HTML, its anchor `href` values and form `action` values
   are extracted with BeautifulSoup.
5. Relative URLs are resolved against the current page.
6. URL fragments such as `#section` are removed.
7. Only URLs with the same `netloc` as the target are queued.
8. Already-seen URLs are skipped.
9. Each endpoint records its method, query parameters, form parameters,
   cookies, and discovery source.
10. Traversal stops when the queue is empty or `max_endpoints` is reached.

The discovery code currently sends `GET` requests only. It identifies form
actions as endpoints but does not submit forms or generate request payloads.
It also does not discover routes that are only created by JavaScript after page
load.

### Endpoint limits and timeout

The CLI defaults are:

```text
timeout:       10 seconds per HTTP request
max-endpoints: 100
```

These can be changed with `--timeout` and `--max-endpoints`.

## How execution works

`AssessmentRunner` in `scanner/runner.py` receives:

- a tuple of vulnerability executors;
- an optional `requests.Session`;
- an HTTP timeout.

Its `run()` method loops in this order:

```python
for endpoint in endpoints:
    for executor in executors:
        executor.execute(endpoint, session, timeout=timeout)
```

For `E` executors and `N` endpoints, the runner creates exactly `E * N`
execution results.

If an executor raises `requests.RequestException`, the runner records the
failure in `ExecutionResult.error` instead of silently dropping the test. The
other executor/endpoint combinations still run.

## How executors work

An executor has:

- a unique `name`;
- an `execute()` method;
- an `ExecutorResult` return value.

The current `SecurityHeadersExecutor` requests each endpoint and checks for:

- `Content-Security-Policy`;
- `X-Content-Type-Options`.

Missing headers produce a failed result with a message. Present headers
produce a passed result.

To add another executor:

1. Create a class in `scanner/executors.py` or a separate module.
2. Give it a unique `name`.
3. Implement `execute(endpoint, session, *, timeout)`.
4. Return an `ExecutorResult`.
5. Add an instance to `ExecutorRegistry.default()`.

For example, after adding `SqlInjectionExecutor`, the registry would contain:

```python
return cls((SecurityHeadersExecutor(), SqlInjectionExecutor()))
```

No additional runner changes are needed. Both executors would run against every
discovered endpoint.

## Running the automated tests

From PowerShell in the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest tests\test_main.py tests\test_scanner.py
```

If the virtual environment has not been created yet:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest tests\test_main.py tests\test_scanner.py
```

The current tests verify:

- valid HTTP and HTTPS CLI URLs are accepted;
- invalid non-HTTP URLs are rejected;
- same-origin links are discovered;
- external-origin links are ignored;
- URL fragments are removed;
- form actions are discovered;
- every executor runs for every endpoint;
- the timeout is passed to each executor;
- the number of results equals endpoints multiplied by executors.

## Running against the included Juice Shop target

The repository includes an optional Docker Compose target based on OWASP Juice
Shop. Start it with:

```powershell
docker compose up -d target
```

Confirm that it is running:

```powershell
docker compose ps
```

Then run the scanner:

```powershell
.\.venv\Scripts\python.exe main.py http://localhost:3000
```

You can use a smaller discovery limit while experimenting:

```powershell
.\.venv\Scripts\python.exe main.py `
    http://localhost:3000 `
    --max-endpoints 20 `
    --timeout 5
```

The output reports:

1. the target URL;
2. the selected mode;
3. the number of discovered endpoints;
4. the number of executor runs;
5. one line for each endpoint/executor pair.

Stop the target when finished:

```powershell
docker compose down
```

Only scan applications that you own or are explicitly authorized to test.

## Running against a small local test site

The scanner can also be tested against any local HTTP application. The
application should return HTML containing links or forms. For example, a page
with:

```html
<a href="/users">Users</a>
<form action="/login" method="post"></form>
```

should result in these discovered endpoints:

```text
/
/users
/login
```

The four vulnerability executors use safe GET-based heuristics:

- `idor` probes adjacent numeric identifiers and flags two readable responses.
- `path-traversal` probes an encoded `../../etc/passwd` path and looks for known
  file-content markers.
- `sqli` adds a quote probe parameter and looks for common SQL error signatures.
- `xss` adds an HTML canary parameter and detects unencoded reflection.

These are indicators, not proofs. They can produce false positives and false
negatives, and they do not submit forms or authenticate as another user.

## Semgrep, local AI, and pipeline smoke tests

The `url+codebase` mode now exercises the static-analysis integration:

```powershell
.\.venv\Scripts\python.exe main.py http://localhost:3000 `
    --mode url+codebase --codebase . --max-endpoints 20
```

This invokes:

```text
endpoint discovery -> Semgrep JSON scan -> all four executors
```

Semgrep must be installed and available on `PATH` (or installed in the
configured virtual environment). Semgrep exit code `1`, which means findings
were found, is treated as a successful scan; other failures are reported.

To verify local Ollama model discovery:

```powershell
.\.venv\Scripts\python.exe main.py http://localhost:3000 `
    --llm-provider local
```

This calls Ollama's `/api/tags` endpoint and logs available models. The
provider adapter also has a `/api/generate` method, but the current pipeline
does not ask an AI model to select or prioritize tests. Every endpoint still
receives all four executors.

The programmatic equivalent is `run_pipeline()` in `pipeline.py`. It returns
the discovered endpoints, executor results, and parsed Semgrep findings in one
typed result object.

## Reading the results

Example:

```text
INFO: Discovered 3 endpoint(s); executed 12 test(s)
INFO: [FAIL] xss @ http://localhost:3000/: XSS canary was reflected without HTML encoding
```

`PASS` means the executor's check passed. `FAIL` means the check found the
condition it reports as vulnerable or incomplete. A request error is also
reported as `FAIL` with the request error text.

The current CLI is a diagnostic runner and always returns exit code `0` after
the run completes. It does not yet provide a CI failure policy, persistent
JSON output, authentication support, retries, or a vulnerability severity
model.

If the target cannot be reached during initial discovery, the CLI now prints a
short error and returns exit code `2` instead of showing a long Python
traceback. This usually means the target container is still starting, is not
running, or is not listening on the requested port. Check it with:

```powershell
docker compose ps
Invoke-WebRequest http://localhost:3000
```

For Juice Shop, start or restart the target with:

```powershell
docker compose up -d target
```

## Important current limitations

- Four requested vulnerability executors are implemented and registered:
  IDOR, path traversal, SQL injection, and XSS.
- The security-headers executor is available but is not part of the default
  four-executor registry.
- All requests are currently `GET` requests.
- Forms are discovered but not submitted.
- JavaScript-rendered routes are not discovered.
- Authentication and cookies are not configured by the CLI.
- No AI test selection or prioritization exists.
- Results are logged but not saved to a report file.
- The CLI does not currently return a non-zero exit code for failed checks.
- The scanner should only be used against authorized targets.

## Browser and API discovery

For JavaScript applications such as Juice Shop, install Chromium for
Playwright and enable browser discovery:

```powershell
python -m pip install -r requirements.txt
playwright install chromium
.\.venv\Scripts\python.exe main.py http://localhost:3000 `
    --browser-discovery --max-endpoints 100
```

This loads the application in headless Chromium and records same-origin URLs
observed in browser requests, including client-side navigation and API calls.
The normal HTML crawler and browser results are merged and deduplicated.

This is not a mathematical guarantee of every possible endpoint. Authenticated
routes, routes requiring user interaction, lazy-loaded screens, and API
endpoints never exercised during page load require additional crawl scenarios
or codebase/API specification analysis. Forms are not submitted automatically
because that could mutate target data.
