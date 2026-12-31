# InvoiceIQ

**AI-assisted Accounts Payable (AP) invoice processing and validation**

InvoiceIQ is a full-stack invoice-processing application that accepts PDF invoices, extracts structured invoice information, validates it against vendor and purchase-order records, routes exceptions for human review, and maintains an audit trail of processing decisions.

The project is designed to demonstrate an end-to-end accounts-payable workflow: document intake, data extraction, deterministic validation, decisioning, persistence, manual review, and operational visibility.

---

## Contents

- [Overview](#overview)
- [Key capabilities](#key-capabilities)
- [How the workflow works](#how-the-workflow-works)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Architecture](#architecture)
- [Data model](#data-model)
- [Invoice decision rules](#invoice-decision-rules)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Running the application](#running-the-application)
- [API reference](#api-reference)
- [Frontend functionality](#frontend-functionality)
- [Database and demo data](#database-and-demo-data)
- [Testing checklist](#testing-checklist)
- [Deployment notes](#deployment-notes)
- [Security and limitations](#security-and-limitations)
- [Troubleshooting](#troubleshooting)

---

## Business problem and AP use case

Accounts Payable (AP) is the business function responsible for managing amounts a company owes to vendors and suppliers. AP teams receive invoices as PDFs, scans, and email attachments. They must identify the vendor, read invoice details, match the invoice to an authorised purchase order, verify amounts, detect duplicate submissions, decide whether the invoice can proceed, and retain evidence for audit and payment processing. Manual processing is time-consuming and can lead to duplicate payments, missed discrepancies, or invoices from unknown or inactive vendors being processed incorrectly.

InvoiceIQ automates initial document extraction and validation, then routes uncertain cases to a human reviewer. It supports AP decision-making; it does not transfer money or execute vendor payments.

**Business terminology:** An invoice is a vendor's request for payment; a purchase order (PO) is the buyer's authorisation for a purchase; a vendor is a registered supplier; and manual review is a human investigation when automated checks cannot safely determine the outcome.

## Overview

InvoiceIQ provides a small, explainable AP automation workflow. A user uploads a PDF invoice through the React interface. The FastAPI backend extracts the document text, uses an AI model to identify invoice fields, validates the extracted data against business records, and returns a decision with the checks and reason.

The application supports three canonical invoice outcomes:

| Status | Meaning |
|---|---|
| `approved` | The configured vendor, duplicate, and purchase-order checks passed. |
| `manual_review` | An exception requires a human decision, such as an unknown vendor or missing/invalid purchase order. |
| `rejected` | A hard validation failure occurred, such as an inactive vendor or duplicate invoice. |

The system stores invoice records and audit events in a relational database. Users can inspect invoices, review exceptions, record decisions, and inspect the audit history from the dashboard.

## Key capabilities

### 1. PDF invoice intake
- Accepts PDF uploads.
- Rejects non-PDF files and empty uploads.
- Extracts embedded PDF text using PyMuPDF.
- Falls back to Tesseract OCR when the PDF has no embedded readable text.
- Reports the extraction method and page count in the processing response.

### 2. AI-assisted field extraction
The extracted document text is sent to an LLM to identify:
- Vendor name
- Invoice number
- Purchase order number
- Invoice date
- Due date
- Subtotal
- Tax
- Total amount
- Currency

The extraction prompt instructs the model to use only information present in the invoice and not invent missing values. The response is validated against a Pydantic schema before business rules are evaluated.

### 3. Deterministic validation and decisioning
AI is used for document understanding, while the business decision is made by Python validation rules. This separation makes the decision process easier to inspect and explain.

The current rules check:
- Whether the vendor exists.
- Whether the vendor is active.
- Whether the invoice is a duplicate for that vendor.
- Whether a purchase order number is present.
- Whether the purchase order matches the vendor.
- Whether the invoice amount matches the purchase-order amount, as implemented by the purchase-order matcher.

### 4. Human-in-the-loop review
- Lists invoices with the `manual_review` status.
- Allows a reviewer to approve or reject an invoice.
- Stores the reviewer comment and review timestamp.
- Creates an audit event for the human decision.

### 5. Invoice and audit management
- View invoice history and individual invoice details.
- Filter invoice history by status and paginate using query parameters.
- View all audit events or filter by invoice ID or decision.
- View audit history for an individual invoice.
- Refresh invoice, review, and audit data from the dashboard.
- Delete an individual invoice and its associated audit history.
- Reset all invoice records and audit logs for a fresh demo. Vendor and purchase-order records are preserved.

### 6. Demo user interface
- Name-based entry screen and logout.
- Displays the entered user's name and initials.
- Dashboard sections for overview, invoices, upload, manual review, and audit logs.
- Dark/light theme controls where available in the interface.
- Browser tab title and custom SVG favicon.

> **Important:** The name-based entry screen is a demo convenience, not real authentication. It does not verify identity or restrict API access.

---

## How the workflow works

1. **Upload:** The user selects a PDF invoice in the frontend.
2. **Read the PDF:** The backend attempts embedded text extraction with PyMuPDF.
3. **OCR fallback:** If no readable embedded text is found, the backend renders PDF pages and runs Tesseract OCR.
4. **Extract fields:** The extracted text is passed to the configured LLM. The returned JSON is validated as an `InvoiceData` object.
5. **Validate business data:** The rules engine checks vendor, active status, duplicate invoice number, and purchase-order details.
6. **Decide:** The rules engine returns `approved`, `manual_review`, or `rejected`, together with a reason and individual check results.
7. **Persist:** Where applicable, the invoice is saved and an audit event is recorded. Duplicate attempts and extraction failures can also be logged even when no invoice row is created.
8. **Review exceptions:** A user can open Manual Review, add a comment, and approve or reject a pending invoice.
9. **Inspect history:** Invoice and audit views expose the processing outcome and subsequent human decision.

### High-level flow

```text
React frontend
     |
     | PDF upload
     v
FastAPI API
     |
     v
PyMuPDF text extraction
     |
     +---- no readable text ----> Tesseract OCR
     |
     v
LLM field extraction
     |
     v
Pydantic data validation
     |
     v
Deterministic rules engine
     |
     +---- Vendor validation
     +---- Active vendor check
     +---- Duplicate detection
     +---- Purchase-order validation
     |
     v
Decision: approved / manual_review / rejected
     |
     v
SQLAlchemy database + audit events
     |
     v
Dashboard / Manual Review / Audit Logs
```

---

## Technology stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React 19 | Dashboard and user interactions |
| Frontend tooling | Vite | Local development and production build |
| Backend | Python, FastAPI | REST API and application workflow |
| API server | Uvicorn | Runs the FastAPI application |
| ORM | SQLAlchemy | Database models and queries |
| Validation | Pydantic | Validates extracted invoice data and API responses |
| PDF text extraction | PyMuPDF | Reads embedded PDF text and renders pages |
| OCR | Tesseract, pytesseract, Pillow | Extracts text from scanned PDFs |
| LLM option 1 | Groq API | Hosted model-based invoice field extraction |
| LLM option 2 | Ollama | Local model-based invoice field extraction |
| Database | SQLite by default | Stores vendors, purchase orders, invoices, and audit logs |
| HTTP client | Requests | Calls the configured AI service |

The source code defaults GROQ_MODEL to openai/gpt-oss-20b. The deployed configuration described in the project notes uses Groq with openai/gpt-oss-120b, supplied through the GROQ_MODEL environment variable. If GROQ_API_KEY is not configured, the code attempts the local Ollama endpoint and defaults to qwen3.5:4b.

---

## Project structure

The main repository layout is:

```text
InvoiceIQ/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── seed_demo_data.py
│   ├── requirements.txt
│   ├── services/
│   │   ├── llm_extractor.py
│   │   ├── ocr_service.py
│   │   ├── pdf_extractor.py
│   │   ├── rules_engine.py
│   │   ├── vendor_matcher.py
│   │   └── po_matcher.py
│   └── workflows/
│       └── invoice_workflow.py
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api.js
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

Some local-only files, such as the SQLite database, virtual environment, environment variables, and installed dependencies, are not source files and should not be committed.

### Important backend modules

| File | Responsibility |
|---|---|
| `main.py` | FastAPI app, CORS, startup initialization, API routes, and error handling |
| `database.py` | SQLAlchemy engine, session factory, and database dependency |
| `models.py` | Vendor, PurchaseOrder, Invoice, and AuditLog ORM models |
| `schemas.py` | Pydantic input and response schemas |
| `seed_demo_data.py` | Inserts the demo vendor and purchase order if they do not exist |
| `services/pdf_extractor.py` | Extracts embedded text from PDFs |
| `services/ocr_service.py` | Performs OCR on scanned PDF pages |
| `services/llm_extractor.py` | Builds the extraction prompt and calls Groq or Ollama |
| `services/rules_engine.py` | Applies deterministic invoice validation rules |
| `workflows/invoice_workflow.py` | Orchestrates extraction, validation, persistence, and audit logging |

---

## Architecture

The frontend communicates with the backend through HTTP requests. The frontend API base URL is configured with `VITE_API_BASE_URL`; if it is not set, the code defaults to `http://127.0.0.1:8000`.

The backend exposes the REST API through FastAPI. SQLAlchemy handles persistence. The invoice workflow coordinates PDF extraction, OCR fallback, LLM extraction, rule evaluation, invoice persistence, and audit logging.

The AI model does not make the final approval decision. The rules engine evaluates the extracted fields against stored business records and returns the decision.

---

## Data model

The current SQLAlchemy models are:

### Vendor
- `id`: primary key
- `vendor_name`: unique vendor name
- `email`: optional contact email
- `is_active`: active/inactive flag

A vendor can have multiple purchase orders and invoices.

### PurchaseOrder
- `id`: primary key
- `po_number`: unique purchase-order number
- `vendor_id`: foreign key to Vendor
- `po_amount`: purchase-order amount
- `status`: purchase-order status

A purchase order belongs to a vendor and can be linked to invoices.

### Invoice
- `id`: primary key
- `vendor_id`: foreign key to Vendor
- `purchase_order_id`: optional foreign key to PurchaseOrder
- `invoice_number`: invoice identifier
- `invoice_date` and `due_date`
- `subtotal`, `tax`, and `total_amount`
- `currency` and `status`
- `reviewed_at` and `reviewer_comment`

A unique constraint prevents the same invoice number from being stored more than once for the same vendor.

### AuditLog
- `id`: primary key
- `invoice_id`: optional foreign key to Invoice
- `filename`: optional uploaded filename
- `event_type`: event classification
- `decision`: optional decision
- `reason`: optional explanation
- `created_at`: event timestamp

The invoice ID is nullable so that failed extraction or rejected duplicate attempts can be logged even when no invoice record exists.

---

## Invoice decision rules

The current rules engine evaluates invoices in this order:

| Order | Check | Result when it fails |
|---|---|---|
| 1 | Vendor exists | `manual_review` |
| 2 | Vendor is active | `rejected` |
| 3 | Invoice is not a duplicate for the vendor | `rejected` |
| 4 | Purchase-order number is present | `manual_review` |
| 5 | Purchase order matches the vendor and amount | `manual_review` |
| 6 | All checks pass | `approved` |

The exact reason and individual check statuses are returned in the upload response. The order matters: evaluation stops when a rule produces an exception or rejection.

---

## AI extraction and prompt design

The LLM converts unstructured invoice text into structured fields: vendor name, invoice number, PO number, invoice date, due date, subtotal, tax, total amount, and currency. The prompt instructs the model to extract only information explicitly present, never invent missing values, format dates as YYYY-MM-DD, use numbers for monetary amounts, use null for unavailable optional fields, and return only a JSON object. The response is validated using the Pydantic InvoiceData schema. The extractor also attempts targeted label-based recovery for a missing PO number or due date from the original text.

The Groq request uses JSON response mode and temperature 0. The model extracts candidate facts; it does not approve invoices. Python rules independently evaluate the extracted fields against database records.

## Business scenarios and amount tolerance

| Scenario | Expected outcome | Explanation |
|---|---|---|
| Known active vendor, approved PO, amount within tolerance | approved | Required checks pass. |
| Vendor not found | manual_review | Vendor identity needs investigation. |
| Vendor is inactive | rejected | Vendor is not eligible for processing. |
| Duplicate invoice for the same vendor | rejected | Prevents the same liability from being processed twice. |
| Missing PO number | manual_review | AP needs to investigate the missing reference. |
| PO does not exist or belongs to another vendor | manual_review | Invoice cannot be matched to the supplied PO. |
| PO is not approved | manual_review | Purchase authorisation needs investigation. |
| Amount outside tolerance | manual_review | Amount discrepancy requires review. |
| Scanned invoice | OCR runs before extraction | Final decision still depends on extracted fields and rules. |

The current code in backend/services/po_matcher.py sets AMOUNT_TOLERANCE to 0.02 (2%). For a PO amount of ₹99,000, the permitted difference is ₹1,980 and the accepted range is ₹97,020 to ₹100,980. An invoice for ₹105,000 is outside this range and is sent to manual review. This is a configurable demonstration assumption, not a universal accounting standard.

A duplicate example: if a vendor's invoice INV-001 is processed and then submitted again, InvoiceIQ checks the vendor and invoice-number combination. The repeat attempt is rejected rather than stored as another invoice, helping prevent duplicate liabilities.

## Getting started

### Prerequisites

Install the following:

- Python 3.10 or later (use a version supported by the installed dependencies).
- Node.js and npm.
- Git.
- Tesseract OCR if you need scanned-PDF support.
- Either a Groq API key or a locally running Ollama installation and model.

You can run the application locally without a hosted frontend or backend platform.

### 1. Clone the repository

```bash
git clone https://github.com/AryamanNarula643/InvoiceIQ.git
cd InvoiceIQ
```

### 2. Set up the backend

From the repository root:

**Windows PowerShell**

```powershell
cd backend
py -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script activation, you can allow it for the current terminal process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

If you created the environment using the command above, activate it from the repository root using `.\.venv\Scripts\Activate.ps1`.

**macOS / Linux**

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Install Tesseract OCR

Tesseract is required for scanned PDFs. PDFs that already contain embedded text can use the PyMuPDF extraction path without OCR.

- **Windows:** Install Tesseract OCR and make sure the executable is on PATH. If it is not, set `TESSERACT_CMD` to the full path of `tesseract.exe`.
- **Ubuntu/Debian:** install the `tesseract-ocr` system package.
- **macOS:** install Tesseract using your preferred package manager.

The OCR implementation currently uses the English language data (`eng`).

### 4. Configure the LLM

Choose one of the following.

#### Option A: Groq API

Set the key in the environment where the backend process will run. Do not commit the key to Git.

**Windows PowerShell (current terminal only):**

```powershell
$env:GROQ_API_KEY = "YOUR_GROQ_API_KEY"
```

Optional model override:

```powershell
$env:GROQ_MODEL = "openai/gpt-oss-20b"
```

#### Option B: Local Ollama

Install and start Ollama, then pull the model:

```bash
ollama pull qwen3.5:4b
```

The backend defaults to:

- URL: `http://localhost:11434/api/generate`
- Model: `qwen3.5:4b`

Optional overrides:

```powershell
$env:OLLAMA_URL = "http://localhost:11434/api/generate"
$env:OLLAMA_MODEL = "qwen3.5:4b"
```

The extractor uses Groq when `GROQ_API_KEY` is present. Otherwise, it attempts to use Ollama. Ensure the selected service is running and reachable by the backend.

### 5. Configure frontend-to-backend URL

For local development, the frontend defaults to:

```text
http://127.0.0.1:8000
```

To override it, create `frontend/.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

For a remote deployment, set this to the reachable backend API base URL. Do not include a trailing path such as `/docs`.

### 6. Start the backend

From the repository root, with the virtual environment activated:

```powershell
cd backend
python -m uvicorn main:app --reload
```

The API will normally be available at:

- API root: http://127.0.0.1:8000/
- Health: http://127.0.0.1:8000/health
- Interactive Swagger documentation: http://127.0.0.1:8000/docs

### 7. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite, normally http://localhost:5173.

### 8. Build the frontend

To create and verify a production frontend build:

```bash
cd frontend
npm run build
```

The generated production assets are written to `frontend/dist/`.

---

## Configuration

| Variable | Used by | Default | Purpose |
|---|---|---|---|
| `GROQ_API_KEY` | Backend | Not set | Enables Groq-hosted extraction when present |
| `GROQ_MODEL` | Backend | `openai/gpt-oss-20b` | Groq model name |
| `OLLAMA_URL` | Backend | `http://localhost:11434/api/generate` | Local Ollama generate endpoint |
| `OLLAMA_MODEL` | Backend | `qwen3.5:4b` | Local Ollama model |
| `TESSERACT_CMD` | Backend | System PATH | Optional full path to Tesseract executable |
| `FRONTEND_ORIGINS` | Backend | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated CORS allowlist |
| `VITE_API_BASE_URL` | Frontend | `http://127.0.0.1:8000` | FastAPI base URL used by the browser |

The default database URL in `backend/database.py` is:

```text
sqlite:///./invoiceiq.db
```

Because this is a relative SQLite path, the database file is created relative to the backend process's working directory. Start Uvicorn from the `backend` directory to keep the database in the expected location.

---

## API reference

Interactive API documentation is available at `/docs` when the backend is running.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Basic welcome and running status |
| GET | `/health` | Health check |
| POST | `/invoices/upload` | Upload and process a PDF invoice |
| GET | `/invoices` | List invoices, with optional status filter and pagination |
| GET | `/invoices/review` | List invoices requiring manual review |
| PATCH | `/invoices/{invoice_id}/review` | Approve or reject a manual-review invoice |
| GET | `/audit-logs` | List audit events, with optional filters and pagination |
| DELETE | `/invoices/{invoice_id}` | Delete one invoice and its associated audit history |
| DELETE | `/invoices` | Delete all invoices and all audit events |
| GET | `/invoices/{invoice_id}` | Retrieve one invoice |
| GET | `/invoices/{invoice_id}/audit` | Retrieve audit history for one invoice |

### Upload an invoice

`POST /invoices/upload`

Send a PDF as multipart form data using the field name `file`.

Example using curl:

```bash
curl -X POST "http://127.0.0.1:8000/invoices/upload" \
  -H "accept: application/json" \
  -F "file=@sample-invoice.pdf"
```

The response includes the filename, extraction method, page count, extracted invoice data, decision, reason, validation checks, and whether the invoice was saved.

Possible processing outcomes include:
- A saved invoice with an `approved` or `manual_review` status.
- A rejected result for a duplicate or other hard validation failure.
- An extraction failure if neither embedded text nor OCR produces readable text.

### List invoices

`GET /invoices`

Supported query parameters:
- `status`: optional status filter, case-insensitive.
- `skip`: number of records to skip; default `0`.
- `limit`: page size from 1 to 100; default `20`.

Examples:

```text
GET /invoices
GET /invoices?status=approved
GET /invoices?status=manual_review&skip=0&limit=20
```

### Review an invoice

`PATCH /invoices/{invoice_id}/review`

JSON request body:

```json
{
  "decision": "approved",
  "reviewer_comment": "Verified invoice details and supporting documentation."
}
```

The decision must be `approved` or `rejected`. The invoice must currently have the `manual_review` status. The backend stores the reviewer comment and timestamp and writes a `MANUAL_REVIEW_COMPLETED` audit event.

### Query audit events

`GET /audit-logs`

Supported query parameters:
- `invoice_id`: optional invoice ID filter.
- `decision`: optional decision filter.
- `skip`: default `0`.
- `limit`: default `20`, maximum `100`.

Examples:

```text
GET /audit-logs
GET /audit-logs?invoice_id=1
GET /audit-logs?decision=rejected
```

### Delete one invoice

`DELETE /invoices/{invoice_id}`

Deletes the specified invoice and audit rows linked to that invoice. Returns 404 if the invoice does not exist.

### Reset the demo

`DELETE /invoices`

This is a destructive operation. It deletes:
- All invoice records.
- All audit events, including events whose invoice ID is null (for example, rejected duplicate attempts or extraction failures).

It preserves:
- Vendor records.
- Purchase-order records.

The frontend asks for confirmation before performing either delete operation. The API itself does not implement authentication or role-based authorization, so do not expose it as a protected production administration endpoint without adding access control.

---

## Frontend functionality

The dashboard currently contains these sections:

| Section | What it provides |
|---|---|
| Overview | Summary view of invoice activity |
| Invoices | Invoice history, details, refresh, individual delete, and reset |
| Upload Invoice | PDF selection, processing, extraction summary, decision, and validation checks |
| Manual Review | Pending exceptions and reviewer approve/reject actions |
| Audit Logs | System events and processing/review explanations |

The user-entered name is stored in browser local storage under `invoiceiq_user`. Logging out clears that value from the browser.

---

## Database and demo data

At backend startup:
1. SQLAlchemy creates tables that do not already exist.
2. `seed_demo_data.py` ensures that a demo vendor and a demo purchase order exist.

The current demo records are:
- Vendor: `ABC Technologies Pvt. Ltd.`
- Purchase order: `PO-2026-001`
- Purchase-order amount: `99000`

The seed operation checks whether these records already exist before inserting them, so it does not create a new copy on every restart.

The reset endpoint does not delete vendor or purchase-order records. It clears invoice and audit history so a new demo can be started while retaining the reference data.

---

## Testing checklist

Use a local database or disposable demo data for destructive tests.

### Application startup
- [ ] Backend starts with Uvicorn.
- [ ] `GET /health` returns a healthy status.
- [ ] Frontend starts with Vite.
- [ ] Frontend can communicate with the configured API URL.

### Upload and extraction
- [ ] A text-based PDF is accepted.
- [ ] A scanned PDF uses OCR when Tesseract is installed.
- [ ] A non-PDF file is rejected.
- [ ] An empty file is rejected.
- [ ] Missing or unreadable document text is reported as an extraction failure.
- [ ] Extracted fields are validated before business rules run.

### Business rules
- [ ] A known active vendor can pass vendor validation.
- [ ] An unknown vendor is routed to manual review.
- [ ] An inactive vendor is rejected.
- [ ] A duplicate vendor/invoice-number combination is rejected.
- [ ] A missing purchase-order number is routed to manual review.
- [ ] A missing or mismatched purchase order is routed to manual review.
- [ ] A valid invoice and matching purchase order can be approved.

### Human review and audit
- [ ] A manual-review invoice appears in the review queue.
- [ ] A reviewer can approve it with a comment.
- [ ] A reviewer can reject it with a comment.
- [ ] The review timestamp and comment are saved.
- [ ] A manual-review audit event is created.
- [ ] Audit logs can be filtered and inspected.

### Invoice management and UI
- [ ] Name-based demo entry and logout work.
- [ ] Invoice list refresh works.
- [ ] Individual deletion asks for confirmation and removes the invoice and linked audit history.
- [ ] Reset asks for confirmation and clears all invoices and audit events.
- [ ] Vendor and purchase-order records remain after reset.
- [ ] The frontend build completes with `npm run build`.

---

## Deployment architecture and public access

The project notes describe a hosted architecture with a React/Vite frontend on Vercel and a FastAPI backend on Render. The backend Dockerfile installs Tesseract OCR, and the backend calls Groq for hosted LLM extraction. The browser sends API requests from the frontend to the backend.

The project has also been operated through a Raspberry Pi server with a Cloudflare Tunnel URL. That arrangement is manually maintained: changes are pushed to GitHub, the server maintainer pulls the selected branch, updates the application, and restarts the services. A GitHub merge alone does not deploy changes. These are distinct deployment arrangements; confirm which one currently serves the public demo before sharing a link or recording. Public URLs are not hard-coded here because they must be verified from the live deployment configuration.

For Render, the backend Dockerfile uses the platform-provided PORT variable and listens on 0.0.0.0. Configure FRONTEND_ORIGINS with the exact frontend origin and VITE_API_BASE_URL with the reachable backend base URL. SQLite data on an ephemeral/free hosting filesystem may disappear after a restart, redeploy, or instance replacement. Confirm persistent storage before relying on hosted demo records.

| Component | Role |
|---|---|
| Vercel (hosted architecture option) | Serves the built React/Vite frontend |
| Render (hosted architecture option) | Runs the FastAPI backend container |
| Docker | Packages backend dependencies and Tesseract |
| Groq | Runs the configured hosted extraction model |
| Raspberry Pi + Cloudflare Tunnel | Alternative manually updated server arrangement used for demonstrations |

## Demo preparation

Prepare synthetic sample invoices and reset the demo database before recording. The essential scenarios are:
1. **Valid invoice:** Known active vendor, approved PO, and amount within tolerance. Show extraction, passed checks, and approval.
2. **Missing-PO invoice:** Leave the PO number absent. Show manual review rather than guessing.
3. **Amount-mismatch invoice:** Use an amount outside the 2% tolerance and show the manual-review outcome.
4. **Scanned invoice:** Use an image-based PDF to demonstrate Tesseract OCR before AI extraction.
5. **Duplicate upload:** Upload an invoice, then submit the same vendor/invoice-number combination again to demonstrate duplicate rejection and audit history.

### Suggested five-minute demonstration

| Approx. time | Demonstration |
|---|---|
| 0:00–0:40 | Explain the AP problem and what InvoiceIQ automates. |
| 0:40–1:20 | Show the dashboard and upload a valid invoice. |
| 1:20–2:10 | Show extracted fields and deterministic validation checks. |
| 2:10–3:00 | Upload a missing-PO or amount-mismatch invoice and resolve it through Manual Review. |
| 3:00–3:40 | Upload a scanned invoice to demonstrate OCR fallback. |
| 3:40–4:20 | Demonstrate duplicate detection and audit history. |
| 4:20–5:00 | Summarise human review, traceability, and business value. |

Immediately before recording, verify the public frontend URL, backend health endpoint, LLM availability, sample data, and that the demo database contains no unintended records. Use synthetic invoices rather than confidential financial documents.

## Technical and business concepts to understand

A project presenter should be able to explain: what Accounts Payable does; the difference between a vendor, invoice, and PO; why invoice-to-PO matching is required; how duplicate invoices create financial risk; why missing or inconsistent data requires manual review; why AI is used for extraction rather than final approval; why deterministic rules are used for financial decisions; what can go wrong with OCR or LLM extraction; and how database records and audit events provide traceability.

The product story should be: AP problem → document extraction → deterministic validation → human review → audit traceability → operational outcome. InvoiceIQ aims to reduce repetitive manual checks, catch common exceptions earlier, and give AP teams better visibility. It does not initiate payments.

## Deployment notes

The project has been run locally and is also intended to be hosted on a Raspberry Pi using the repository as the source of truth.

The current Raspberry Pi update process is manual:
1. Changes are committed and pushed to GitHub.
2. The person maintaining the Raspberry Pi pulls the required branch (normally `main` after a PR is merged).
3. The backend/frontend deployment is updated and the relevant services are restarted using the server's existing setup.
4. The deployed application is checked after the update.

A GitHub push or PR merge does **not** automatically deploy the application. No automatic deployment workflow is documented here.

For a remote deployment, make sure:
- The frontend's `VITE_API_BASE_URL` points to the reachable backend.
- The backend CORS allowlist includes the actual frontend origin through `FRONTEND_ORIGINS`.
- The LLM provider configuration is present on the server.
- Tesseract is installed on the server if scanned PDFs need OCR.
- Database files and secrets are stored on the server and are not committed to Git.

---

## Security and limitations

- The name-based login is not authentication. Any visitor can enter a name, and the UI does not enforce real user permissions.
- Backend endpoints currently do not have authentication or authorization. The delete and reset endpoints are therefore destructive administrative operations and must not be exposed publicly without access controls.
- API keys must be stored as environment variables or server-side secrets. Never commit keys, tokens, passwords, or private environment files.
- Uploaded invoice content can contain sensitive financial and personal information. Use test documents when demonstrating the application and restrict access to the deployed service.
- LLM extraction can make mistakes. Validate extracted fields and rely on the deterministic rules and human-review process rather than treating model output as authoritative.
- OCR quality depends on scan resolution, layout, language data, and document quality. The current OCR language is English.
- The default database is SQLite. A production multi-user deployment may require a managed database, backups, migrations, and concurrency planning.
- The reset endpoint permanently removes invoice and audit history. It is intended for demo resets, not normal production operations.
- The current API uses simple offset/limit pagination and does not provide a total-count envelope.
- This README describes the implementation in the repository. It does not claim that authentication, automated deployment, or production-grade security has been implemented.

---

## Troubleshooting

### Frontend cannot reach the backend
- Confirm Uvicorn is running.
- Check the backend URL in `VITE_API_BASE_URL`.
- Check that the backend CORS allowlist includes the frontend origin.
- Restart Vite after changing frontend environment variables.

### AI extraction fails
- If using Groq, verify that `GROQ_API_KEY` is set in the backend process environment and that the selected model is available.
- If using Ollama, verify that Ollama is running, the configured model has been pulled, and `OLLAMA_URL` is reachable from the backend.
- Do not paste API keys into source code, GitHub issues, screenshots, or chat logs.

### OCR fails
- Verify Tesseract is installed.
- Verify `tesseract.exe` is on PATH on Windows, or set `TESSERACT_CMD` to its full path.
- Confirm English language data is installed.
- Try a clearer, higher-resolution PDF scan.

### Database appears empty or a different database is being used
- Check the working directory from which Uvicorn was started.
- The SQLite URL is relative: `sqlite:///./invoiceiq.db`.
- Start Uvicorn from the `backend` directory to use the expected backend database file.

### PowerShell cannot activate the virtual environment
Run the following in the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

If the environment is located inside the repository root, activate it from that root. If it is located elsewhere, adjust the path accordingly.

---

## Contributing and Git workflow

Use a feature branch for changes:

```bash
git switch main
git pull origin main
git switch -c feature/your-change
```

After making and testing changes:

```bash
git add .
git commit -m "Describe the change"
git push -u origin feature/your-change
```

Open a pull request from the feature branch into `main`. Review the diff and run the relevant checks before merging. Raspberry Pi deployment is a separate manual step unless an automated deployment pipeline is added later.

---

## Project status

InvoiceIQ currently includes:
- PDF text extraction and OCR fallback.
- AI-assisted structured invoice field extraction.
- Deterministic vendor, duplicate, and purchase-order validation.
- Invoice persistence and audit logging.
- Manual review and reviewer decisions.
- Invoice history, detail, and audit APIs.
- Status filtering and pagination for invoice history and audit events.
- Name-based demo entry, refresh, invoice deletion, and full demo reset.
- React dashboard and FastAPI backend.

Features that are **not** currently provided include secure user authentication, role-based authorization, and automatic Raspberry Pi deployment.

---

## License

No license is specified in this repository at the time this README was written. All rights remain with the repository owner unless a license is added.
