# Beginner Guide to This Project

This guide assumes you are starting with no Python, Docker, or project-structure experience. It explains the files that were created for the thesis skeleton and the basic commands you need to use it.

## 1. What is this project?

The project is a Python program that will eventually assess intentionally vulnerable web applications such as OWASP Juice Shop.

The long-term idea is:

1. Start a vulnerable web application inside a controlled Docker environment.
2. Discover its pages and endpoints.
3. Decide which security tests are useful.
4. Test for SQL injection, XSS, IDOR, and path traversal.
5. Verify whether possible findings are real.
6. Produce an explainable report.

At the moment, only the basic project skeleton exists. The program does not perform real security scanning yet.

## 2. What is Python?

Python is a programming language. A Python file usually ends with `.py` and contains instructions that the Python interpreter can execute.

For example, this command runs the project entry point:

```powershell
python main.py http://localhost:3000
```

Here is what each part means:

- `python` means "start the Python interpreter".
- `main.py` is the file to execute.
- `http://localhost:3000` is an argument given to the program.

Python is useful for this thesis because it has libraries for HTTP requests, HTML parsing, static analysis, automation, Docker integration, testing, and machine learning or language-model APIs.

## 3. What is the Python interpreter?

The interpreter is the program that understands Python code and executes it.

On this computer, VS Code detected Python 3.14. The project is intended to work with Python 3.11 or newer. You can check your installed version with:

```powershell
python --version
```

You may also use the Python launcher on Windows:

```powershell
py --version
```

A version number such as `Python 3.11.9` or `Python 3.14.2` means Python is installed.

## 4. What is a virtual environment (`.venv`)?

A virtual environment is a private Python installation area for one project.

Imagine two projects:

- Project A needs version 1 of a library.
- Project B needs version 2 of the same library.

If both projects use one global Python installation, their dependencies can conflict. A virtual environment keeps each project's packages separate.

The usual Windows setup is:

```powershell
py -3.11 -m venv .venv
```

This means:

- `py -3.11` selects Python 3.11.
- `-m venv` asks Python to create a virtual environment.
- `.venv` is the folder name for that environment.

Activate it in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, your terminal usually shows `(.venv)` at the beginning of the prompt.

Install this project's dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

When you are finished, leave the environment with:

```powershell
deactivate
```

The `.venv` folder is not source code. It contains installed tools and libraries, so it is excluded from Git by `.gitignore`.

## 5. What is `pip`?

`pip` is Python's package installer. A package is reusable code written by someone else.

This project uses packages such as:

- `requests`: sends HTTP requests.
- `beautifulsoup4`: reads and searches HTML.
- `pydantic`: validates structured data.
- `python-dotenv`: loads configuration from `.env` files.
- `semgrep`: planned static-analysis tool for grey-box mode.
- `pytest`: runs automated tests.

The file [requirements.txt](requirements.txt) is a shopping list of packages for this project.

This command installs everything in that list:

```powershell
python -m pip install -r requirements.txt
```

Using `python -m pip` is recommended because it makes sure `pip` belongs to the Python interpreter you are currently using.

## 6. What is `__pycache__`?

When Python runs a file, it may create a folder named `__pycache__` containing compiled helper files with names ending in `.pyc`.

These files help Python start some modules faster. They are generated automatically and are not your original source code.

You do not normally edit or delete them. They are excluded by `.gitignore` because they can be recreated at any time.

If you delete them, nothing important is lost. Python will create them again when needed.

## 7. What is a Python module?

A module is normally one Python file.

For example:

- `discovery/crawler.py` is a module for future crawling.
- `executor/sqli.py` is a module for future SQL injection testing.
- `verifier/models.py` is a module for finding result models.

A module keeps related code together so that the project does not become one giant file.

## 8. What is a Python package?

A package is a folder containing related Python modules. In this project, folders such as `discovery`, `executor`, and `reporter` are packages.

Each package contains an `__init__.py` file. In this skeleton, those files mainly document the package's future purpose.

The structure gives each part of the thesis a clear home:

```text
config/          Configuration and settings
sandbox/         Future Docker lifecycle management
discovery/       Future crawler and endpoint discovery
static_analysis/ Future Semgrep integration
llm_adapter/     Future OpenAI/Ollama adapter boundary
prioritizer/     Future adaptive test selection
executor/        Future vulnerability-specific tests
verifier/        Future confirmation of findings
reporter/        Future explainable reports
```

## 9. What is a stub?

A stub is a small placeholder for code that will be implemented later.

For example, [discovery/crawler.py](discovery/crawler.py) contains a `crawl()` function, but it currently returns an empty list. This gives the project a known place for crawler code without pretending that crawling is already complete.

The executor files also contain `run()` functions. They currently return empty results because real security testing has deliberately not been implemented yet.

This is useful in an initial thesis project because you can build the system step by step instead of writing everything at once.

## 10. What is `main.py`?

[main.py](main.py) is the command-line entry point. It is the first Python file you run.

It currently does three useful things:

1. Requires a target URL.
2. Checks that the URL starts with `http://` or `https://`.
3. Accepts the assessment mode.

Run the default black-box mode:

```powershell
python main.py http://localhost:3000
```

Run the planned grey-box mode:

```powershell
python main.py http://localhost:3000 --mode url+codebase
```

`url-only` means the future scanner will only use what it can observe through the web application.

`url+codebase` means the future scanner may also inspect a supplied source-code directory using static analysis such as Semgrep.

The current CLI only prints the configuration. It does not scan anything.

## 11. What is Docker?

Docker runs software inside containers.

A container is an isolated process environment that includes an application and the files and libraries it needs. It is lighter than creating a complete virtual machine.

For this thesis, Docker is useful because the target applications are intentionally vulnerable. The vulnerable target should run separately from your normal operating system as much as possible.

Docker does not automatically make an application perfectly secure. The final thesis design will still need network restrictions, resource limits, cleanup, logging, and other isolation controls.

## 12. What is Docker Compose?

Docker Compose is a way to describe one or more containers in a YAML file.

This project's [docker-compose.yml](docker-compose.yml) describes one service named `target`:

```yaml
services:
  target:
    image: bkimminich/juice-shop:latest
    container_name: apt-juice-shop
    ports:
      - "3000:3000"
    restart: unless-stopped
```

The important parts are:

- `image`: the packaged OWASP Juice Shop application to run.
- `container_name`: the readable name assigned to the container.
- `ports`: maps your computer's port 3000 to the container's port 3000.
- `restart`: asks Docker to restart the container if it stops unexpectedly.

Start Juice Shop:

```powershell
docker compose up -d
```

The `-d` means "detached": Docker starts the container in the background and gives your terminal back.

Check its status:

```powershell
docker compose ps
```

View its logs:

```powershell
docker compose logs --tail=50 target
```

Open the application at:

```text
http://localhost:3000
```

Stop the application:

```powershell
docker compose down
```

The first startup may take 30 to 60 seconds. If the browser initially says that the page failed to load, check the logs for `Server listening on port 3000`, then refresh the page.

## 13. What is YAML?

YAML is a text format used for configuration. Docker Compose uses YAML.

YAML depends on indentation. These two spaces are meaningful:

```yaml
services:
  target:
    image: bkimminich/juice-shop:latest
```

Do not replace the indentation with random tabs or move keys to different indentation levels.

## 14. What is `requirements.txt`?

[requirements.txt](requirements.txt) lists Python packages and acceptable version ranges.

For example:

```text
requests>=2.32,<3
```

This means the project accepts a `requests` version greater than or equal to `2.32`, but less than version `3`.

The file makes it possible for another computer to install approximately the same dependencies.

## 15. What is `pyproject.toml`?

[pyproject.toml](pyproject.toml) is a standard Python project configuration file.

In this initial project it contains pytest settings:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

This tells pytest:

- Include the project root when looking for imports.
- Look for tests in the `tests` folder.

The file can later hold package metadata, build settings, formatting settings, linting settings, and other Python-tool configuration.

It does not itself run the project and it does not replace `requirements.txt` in this skeleton.

## 16. What is a test?

A test is a small program that checks whether another part of the program behaves as expected.

[tests/test_main.py](tests/test_main.py) checks that:

- The default mode is `url-only`.
- `url+codebase` is accepted.
- Invalid URLs are rejected.

Run tests with:

```powershell
python -m pytest -q
```

If you see `No module named pytest`, activate the correct `.venv` first and install the requirements again:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

## 17. What is `.gitignore`?

[.gitignore](.gitignore) tells Git which generated or private files should not be tracked.

This project ignores:

- `.venv/`: the local Python environment.
- `__pycache__/`: generated Python bytecode.
- `.env`: possible private configuration and API keys.
- `reports/` and `logs/`: future generated output.

Never commit API keys or passwords to a repository.

## 18. What happens when the future scanner is implemented?

The planned data flow is:

```text
Target URL
   |
   v
Sandbox -> Discovery -> Prioritizer -> Executor
                                      |
                                      v
                                  Verifier
                                      |
                                      v
                                  Reporter
```

In grey-box mode, static analysis will also inspect a codebase and provide information to the prioritizer.

The LLM adapter will be an optional helper for planning or explanation. It should remain behind the adapter interface so the rest of the system does not depend directly on OpenAI or Ollama.

## 19. Basic daily workflow

From the project folder:

```powershell
cd C:\Users\User\Desktop\APT
.\.venv\Scripts\Activate.ps1
python main.py http://localhost:3000
```

When you need the target application:

```powershell
docker compose up -d
```

When you finish:

```powershell
docker compose down
deactivate
```

## 20. Important safety rule

Only run this project against applications that you intentionally own or have explicit permission to test. OWASP Juice Shop is designed for legal practice. Do not point future scanning code at random public websites.

## 21. Short dictionary

- **Application**: software that performs a task.
- **Argument**: a value supplied to a command.
- **CLI**: command-line interface; using a program by typing commands.
- **Container**: an isolated environment managed by Docker.
- **Dependency**: external code that a project uses.
- **Endpoint**: a web address or route that an application responds to.
- **Interpreter**: the program that executes Python code.
- **Module**: usually one Python file.
- **Package**: a reusable library, or a folder grouping related Python modules.
- **Repository**: a project folder tracked by Git.
- **Stub**: placeholder code for future implementation.
- **Virtual environment**: a private set of Python packages for one project.
