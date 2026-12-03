# Banking Intelligent Document Processing (IDP)

**Python · Pydantic · pdfplumber · Streamlit · openpyxl · pytest**

A learning and portfolio prototype for processing **synthetic bank vendor invoices**. It extracts structured invoice data, applies deterministic checks, routes exceptions for human review and exports JSON and Excel reports. It is not a production banking system.

## Architecture

```mermaid
flowchart TD
  A[Searchable PDF] --> B[Size limits and injection heuristic]
  B -->|Blocked| H[Human review queue]
  B -->|Allowed| C[Local label parser or optional LLM adapter]
  C --> D[Pydantic schema + arithmetic + source evidence]
  D -->|Invalid or ambiguous| H
  D -->|Valid| E[Validated record]
  H -->|Verified correction| E
  H -->|Reject| R[Rejected record]
  E --> F[JSON audit and Excel export]
  R --> F
```

## Key features

- PDF text extraction and SHA-256 source fingerprint.
- Seven structured invoice fields, supported currency validation and exact decimal arithmetic.
- Source evidence verification; basic prompt injection heuristic and file limits.
- Human review, correction, rejection and illustrative audit records.
- Streamlit dashboard and review queue; JSON and Excel export.
- Optional OpenAI / Azure OpenAI extraction and LangGraph orchestration (not live-tested).

## Quick start (Windows PowerShell, Python 3.10+)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe make_samples.py
.\.venv\Scripts\python.exe idp.py batch
.\.venv\Scripts\python.exe evaluate.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python`. No API key is required for local mode. The sample generator creates six synthetic PDFs and their expected results. The batch generates `outputs/results.json` and `outputs/invoices.xlsx`; evaluation generates `outputs/evaluation.json`.

In the app, click **Process six sample PDFs**. Review exceptions using the source documents. Download results before closing the session. The UI uses session-based storage, not the separate later SQLite experiments.

## Historical local evaluation

| Metric | Result |
|---|---:|
| Correct routing on six synthetic fixtures | 6/6 |
| Correct fields on two valid fixtures | 14/14 |
| Unsafe automatic approvals on fixtures | 0 |
| Automated tests | 9 passed, 1 optional graph test skipped |

These are historical results from the supplied synthetic test package, not an independent benchmark or live LLM accuracy claim. Re-run the evaluation and tests after setup.

| Sample | Expected route |
|---|---|
| 01_valid_aed.pdf | validated |
| 02_valid_usd.pdf | validated |
| 03_bad_total.pdf | needs_review |
| 04_missing_currency.pdf | needs_review |
| 05_injection.pdf | needs_review; approval blocked |
| 06_unsupported_currency.pdf | needs_review |

## Human-in-the-loop demo

Assume a human reviewer has independently verified a corrected synthetic invoice:

```powershell
.\.venv\Scripts\python.exe idp.py review --file 03_bad_total.pdf --decision approve --reviewer demo-reviewer --reason "Verified corrected synthetic invoice" --correction samples/correction_03.json
.\.venv\Scripts\python.exe idp.py review --file 05_injection.pdf --decision reject --reviewer demo-reviewer --reason "Untrusted document instructions"
```

The CLI updates JSON and Excel. Security/ingestion blocks cannot be approved. Re-run batch before evaluating against the original fixture truth.

## Optional AI integrations

Install optional dependencies with `python -m pip install -r requirements-ai.txt`.
Use `python idp.py batch --engine langgraph --output outputs/graph` for optional graph orchestration. This graph does not implement checkpoint-based interrupts.

For OpenAI, set the environment variables `OPENAI_API_KEY` and `OPENAI_MODEL` (a model supporting JSON mode), then run:

```powershell
python idp.py batch --backend openai --engine langgraph --allow-cloud --output outputs/openai
```

For Azure OpenAI, set `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION`, and `AZURE_OPENAI_DEPLOYMENT`, then run:

```powershell
python idp.py batch --backend azure --engine langgraph --allow-cloud --output outputs/azure
```

Use only synthetic inputs. Never commit credentials or actual financial records. Cloud usage may incur charges. Live LLM and LangGraph integrations are unverified; the default local parser uses no LLM. JSON mode is not a guarantee of schema compliance, so independent validation remains necessary.

## Repository structure

| File | Purpose |
|---|---|
| idp.py | Core extraction, validation, routing, review and exports |
| app.py | Streamlit review interface and dashboard |
| make_samples.py | Reproducible synthetic invoice generator |
| evaluate.py | Routing and field-level metrics |
| tests/test_idp.py | Automated regression tests |
| samples/ | Synthetic invoice fixtures and expected results |
| demo_outputs/ | Historical sample outputs and evaluation evidence |
| requirements*.txt | Local and optional dependencies |

## Business application and limitations

The approach could be adapted to supplier invoices, maintenance quotations and purchase orders, subject to organization-specific validation rules and approvals. This is an educational prototype, not a deployed enterprise solution. It has no OCR, authentication, real financial-system integration, production audit security or comprehensive prompt-injection defense. Production development would require role-based access, secure storage, redaction, independent testing and monitoring.

Review, run, and understand the code before presenting the project in an interview.

**Portfolio:** [Mohammed Ashiq Konoth Valappil](https://github.com/MohammedAshiqKV)
