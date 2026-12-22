# RuleShift

**[Launch the live browser edition](https://smriti2303.github.io/smriti-portfolio/demos/ruleshift/)** — try the synthetic data and local processing without installation. The browser edition supports local CSV/TXT/JSON inputs where applicable, tab-session history and exports. For XLSX/PDF/DOCX formats, durable history and the full Python backend, use the local application below.


![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-local%20history-0F80CC?style=flat-square)
![Synthetic data](https://img.shields.io/badge/Data-synthetic-6B7280?style=flat-square)
[![Tests](https://github.com/Smriti2303/RuleShift/actions/workflows/tests.yml/badge.svg)](https://github.com/Smriti2303/RuleShift/actions/workflows/tests.yml)


**See who and what a policy change could affect before it goes live.**

Review changes between business policy versions and replay explicit rules against sample or historical cases. An original, local-first portfolio application for Smriti Mahajan. All included example data is fictional.

![Synthetic demo results](docs/demo-summary.png)

*Visualization of the actual synthetic demo results, not a browser screenshot.*

## Product overview

This is a functional, local-first MVP designed for operations teams and software automation projects. The interactive workspace provides actionable review views instead of a static reporting page.

## What it does

- Upload text, selectable-text PDF or DOCX documents; compare versions line by line.
- Reference source lines and configure a numeric threshold, operator, and decision labels for both versions.
- Replay cases and distinguish changed, unchanged and unverified decisions.
- Map dependencies manually; examine the impact graph, filter outcomes, and export CSV/JSON evidence.

## Workflow

`Compare policy versions → map rule → upload cases → replay → review impact`

## Engineering review: controlled rule replay

- Keep the case dataset fixed while changing one explicit threshold. This isolates the effect of the encoded rule from changes to the input population.
- Inspect cases moving across the boundary, including exact-threshold values and missing/non-numeric values; verify changed, unchanged and unverified outcomes separately.
- Review [rule evaluation and API code](app.py), [tests](tests/) and [computed example evidence](docs/demo-results.json). The dependency map is reviewer-defined rather than automatically inferred.

The core distinction is reproducible decision replay, not automatic interpretation of every clause in a policy document.

## Screenshots and interface

The dashboard includes interactive KPIs, visual summaries, navigation, file imports, review filters, export controls and local run history. The figure above displays results calculated from the included fictional dataset.

![RuleShift running in Chromium with synthetic demonstration data](docs/screenshots/overview.png)

*Actual application screenshot captured by GitHub Actions in Chromium.*

**Gallery:** [Dependencies](docs/screenshots/dependencies.png) · [Documents](docs/screenshots/documents.png) · [Mobile view](docs/screenshots/mobile.png)

The [screenshot workflow](https://github.com/Smriti2303/RuleShift/actions/workflows/screenshots.yml) runs the actual application, validates the demo KPIs, and captures desktop workspace and mobile screenshots as a workflow artifact. To reproduce them locally:

```sh
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
python scripts/capture_screenshots.py
```

PNG captures will appear in `docs/screenshots/`.

## Quick start

```sh
git clone https://github.com/Smriti2303/RuleShift.git
cd RuleShift
```


Use Python 3.11 or 3.12. The application requires no API keys, paid service or external data source.

### Windows

Extract or clone this repository, then double-click `Start_Windows.bat`. Keep the terminal open. If the browser opens before startup completes, refresh after Uvicorn reports that it is running.

### Linux / macOS

```sh
sh start.sh
```

Alternatively, install in a virtual environment:

```sh
python -m venv .venv
# Activate .venv for your operating system first.
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8513
```

Open **http://127.0.0.1:8513**. The synthetic demo loads automatically. OpenAPI documentation: `/docs`.

### Docker (configuration included; not executed in this validation environment)

```sh
docker build -t ruleshift .
docker run --rm -p 127.0.0.1:8513:8513 ruleshift
```

## Demonstration

Fictional approval policy moves a threshold from 25,000 to 50,000. Of 16 cases, 7 decisions change, 8 remain unchanged and 1 lacks valid numeric evidence. See [example files](examples/) and [computed report](docs/demo-results.json).

## Verification

```sh
python -m unittest discover -s tests -v
```

Eight automated backend tests passed in the development environment. A live HTTP check also validated the application page, health and demo endpoints, analysis and report exports; JavaScript syntax and a DOM test harness using the actual HTTP service passed. The GitHub Actions test workflow and real Chromium screenshot workflow both completed successfully, verifying the running dashboard, default demo KPIs and navigation across desktop and mobile capture. Windows launcher and Docker configuration have not been executed.

## Application architecture

```mermaid
flowchart LR
  U[Browser workspace] --> API[FastAPI]
  API --> P[Parsing and analysis]
  P --> R[Reviewable results]
  R --> DB[(SQLite local history)]
  R --> E[Downloadable reports]
  R --> U
```

**Processing flow:** Documents → line diff → reviewer rule mapping → case replay → impact report

| Component | Responsibility |
| --- | --- |
| `app.py` | HTTP routes and core analysis engine |
| `common.py` | Input parsing, local history and output generation |
| `static/` | Original responsive interface and interactive visualizations |
| `examples/` | Fictional files to exercise the workflow |
| `tests/` | Automated engine and API checks |
| `docs/` | Computed demonstration evidence |
| `scripts/` | Browser screenshot capture |

## Technology stack

- FastAPI: upload, validation/replay/reconciliation, reporting APIs.
- Original responsive HTML, CSS and vanilla JavaScript: interaction, visual results and review.
- SQLite: local run history. No cloud or analytics tracking.
- CSV/Excel, JSON and document parsing as applicable.

## Scope and safety

Not an automatic policy interpreter, legal compliance assessment, or ERP integration. The reviewer defines the mapping and verifies dependencies. Scanned PDFs need OCR elsewhere. A replay cannot establish the effect of policies excluded from the encoded rule.

The included launchers bind to the local computer only. This is a single-user portfolio MVP, not a multi-user authenticated production service. Uploaded data may be retained in the local ignored `data/` directory. Use synthetic or authorized data; do not publish real client records. No upstream system is modified. Public repository visibility is not a grant of a software license; licensing remains to be specified.
