# Adaptive Web Application Vulnerability Assessment

Initial thesis project skeleton for adaptive vulnerability assessment in an isolated sandbox, with explainable reporting.

This repository currently provides project structure, a runnable CLI, and a minimal Docker Compose target. It does **not** perform crawling, exploitation, static analysis, LLM calls, verification, or report generation yet.

## Requirements

- Python 3.11 or newer
- Docker Desktop with Docker Compose
- Git (optional, for version control)

## Project structure

```text
.
├── config/              Settings and environment configuration
├── discovery/           Future crawler and endpoint discovery
├── executor/            Future SQLi, XSS, IDOR, and path traversal tests
├── llm_adapter/         Vendor-neutral seam for OpenAI-compatible/Ollama models
├── prioritizer/         Future features, scoring, and assessment history
├── reporter/            Future explainable report generation
├── sandbox/             Future Docker lifecycle and isolation controls
├── static_analysis/     Future Semgrep integration for grey-box mode
├── verifier/            Future finding verification and status models
├── docker-compose.yml   Local OWASP Juice Shop target
├── main.py              Initial CLI entry point
├── requirements.txt     Python dependencies
└── README.md
```

## Setup on Windows

Create and activate a virtual environment in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks script activation, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

## Run the current CLI

The CLI validates the target URL, accepts the planned assessment mode, and logs the received configuration:

```powershell
python main.py http://localhost:3000
python main.py http://localhost:3000 --mode url+codebase
```

The command intentionally stops after configuration logging. No scanning logic is active yet.

## Start the local sandbox target

Start OWASP Juice Shop with Docker Compose:

```powershell
docker compose up -d
```

Open <http://localhost:3000> in a browser, then use that URL with the CLI. To stop and remove the container:

```powershell
docker compose down
```

This is only a basic local container setup. It is not the final thesis isolation or network-segmentation design. Run it only against intentionally vulnerable applications in an environment you control.

## Development checks

Compile-check the Python files without running any future assessment logic:

```powershell
python -m compileall .
```

Run the placeholder test suite when tests are added:

```powershell
python -m pytest
```

## Planned next steps

1. Define a target and endpoint data model shared by discovery and executors.
2. Add controlled request handling and crawler limits.
3. Implement Docker network and resource isolation around the target.
4. Add one vulnerability executor at a time with tests against the sandbox target.
5. Connect verification and explainable reports only after findings have reproducible evidence.
