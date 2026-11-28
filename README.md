# TAHWIL (تحويل)

Agentic inter-hospital patient transfer coordination prototype (Licence 3 ISIL graduation project, Université de Tébessa).

## Overview

TAHWIL assists on-call physicians in placing critically ill patients into appropriate specialist or intensive-care beds. Following strict clinical safety principles:
- **Clinical scores in code:** NEWS2 (National Early Warning Score 2) is computed deterministically in Python from validated vital signs, never estimated by the language model.
- **Tool-managed hospital state:** Candidate hospital capacity is loaded and defensively validated by tools rather than embedded into model prompts.
- **Structured handover:** Transfer summaries follow the clinical **SBAR** (Situation, Background, Assessment, Recommendation) format.

## Repository Layout

```text
TAHWIIL_System/
├── tahwil/                  # Application package
│   ├── agent00.py           # Local Ollama (llama3.1) tool-calling agent
│   ├── functions.py         # NEWS2 calculation, hospital validation/selection, baseline simulation
│   ├── main.py              # Sample transfer entry point
│   ├── schemas.py           # Pydantic input/output validation models
│   └── tools.py             # Tool JSON schemas exposed to the agent
├── tests/                   # Pytest unit and boundary test suite
│   ├── test_baseline_phone_polling.py
│   ├── test_hospital_manager.py
│   ├── test_news2.py
│   └── test_schemas.py
├── data/
│   └── hospitals.json       # Hospital capacity dataset
├── docs/                    # Protocol specifications and design notes
├── pytest.ini
└── requirements.txt
```

## Prerequisites

1. **Python 3.10+**
2. **[Ollama](https://ollama.com/)** running locally with `llama3.1` pulled (required to run the live agent; unit tests run offline without Ollama):
   ```bash
   ollama pull llama3.1
   ollama serve
   ```

## Setup

Create and activate a virtual environment, then install dependencies:

```powershell
# Windows (PowerShell)
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the Test Suite

Run all `pytest` tests from the repository root:

```powershell
pytest
# or on Windows without activating a venv:
py -m pytest
```

## Running the Agent

Ensure the local Ollama service is running (`ollama serve`), then run the sample referral workflow from the repository root:

```powershell
python -m tahwil.main
# or on Windows with the Python launcher:
py -m tahwil.main
```

To point the hospital lookup tool at an alternative dataset path, set the `TAHWIL_HOSPITALS_FILE` environment variable before running.
