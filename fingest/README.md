# Fingest — Financial Statement Ingestion System (Stage 1)

A production-grade financial document ingestion pipeline that extracts, classifies, and stores bank statement transactions using FastAPI, Next.js, MongoDB, and OpenAI.

---

## Architecture Overview

```
fingest/
├── backend/
│   ├── app/
│   │   ├── ai/               # OpenAI classification service
│   │   ├── config/           # Pydantic settings (env-driven)
│   │   ├── db/               # Motor async MongoDB client
│   │   ├── models/           # (extensible) DB model helpers
│   │   ├── parsers/          # Modular file parsers
│   │   │   ├── base_parser.py        # Abstract base class
│   │   │   ├── pdf_parser.py         # pdfplumber + camelot
│   │   │   ├── excel_parser.py       # pandas + openpyxl/xlrd
│   │   │   ├── bank_detector.py      # Keyword-based bank ID
│   │   │   └── metadata_extractor.py # Regex name/account extraction
│   │   ├── routes/           # FastAPI route handlers
│   │   ├── schemas/          # Pydantic v2 data contracts
│   │   ├── services/         # Business logic layer
│   │   │   ├── upload_service.py         # Orchestration service
│   │   │   └── transaction_repository.py # MongoDB data access
│   │   ├── utils/            # Shared utilities
│   │   └── main.py           # App factory & lifespan
│   ├── uploads/              # Uploaded statement files
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── components/       # React UI components
    │   ├── hooks/            # Custom hooks (useUpload)
    │   ├── pages/            # Next.js pages
    │   ├── types/            # TypeScript interfaces
    │   ├── utils/            # API client
    │   └── styles/           # Global CSS + design tokens
    ├── package.json
    └── tsconfig.json
```

---

## Core Data Flow

```
User uploads file
      │
      ▼
[Validation] ─ extension, MIME type, size
      │
      ▼
[Parser Factory] ─ selects PDF or Excel parser
      │
      ├─ [Bank Detector]      ─ HDFC / ICICI / SBI / Axis / etc.
      ├─ [Metadata Extractor] ─ account holder name + account number
      └─ [Transaction Rows]   ─ date, description, debit, credit, balance
      │
      ▼
[AI Classifier] ─ OpenAI gpt-4o-mini per transaction
      │           (sends ONLY description + amount — never raw PDF)
      │
      ▼
[MongoDB]
      ├─ RawTransactions  ─ unprocessed rows
      └─ Income           ─ classified normalized transactions
      │
      ▼
[Frontend Preview] ─ paginated table with AI category badges
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- MongoDB (local or Atlas)
- OpenAI API key

---

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set MONGO_URI, OPENAI_API_KEY

# Run server
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

---

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.local.example .env.local
# Edit NEXT_PUBLIC_API_URL if backend runs on a different port

# Run dev server
npm run dev
```

Frontend available at: http://localhost:3000

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload` | Upload and process a bank statement |
| GET | `/api/v1/transactions` | Paginated normalized transactions |
| GET | `/api/v1/transactions/{name}` | Transactions by account holder |
| GET | `/api/v1/health` | Health check (DB ping) |

---

## MongoDB Collections

### `RawTransactions`

Stores unmodified extracted rows:

| Field | Type | Description |
|-------|------|-------------|
| `account_holder_name` | string | Extracted from statement header |
| `account_no` | string | Extracted account number |
| `raw_date` | string | Raw date string as found in statement |
| `raw_description` | string | Raw narration text |
| `raw_debit` | float | Debit amount |
| `raw_credit` | float | Credit amount |
| `raw_balance` | float | Running balance |
| `source_file` | string | Uploaded filename |
| `bank_name` | string | Detected bank |
| `extraction_status` | string | `extracted` / `failed` |

### `Income`

Stores classified and normalized transactions:

| Field | Type | Description |
|-------|------|-------------|
| `account_holder_name` | string | Account holder |
| `account_no` | string | Account number |
| `transaction_date` | string | Normalized date |
| `description` | string | Cleaned description |
| `event_type` | string | `Income` / `Expense` / `Investment Debit` / `Investment Credit` |
| `event_subtype` | string | `Salary` / `Dividend` / `Interest` / `Any Expense` / ... |
| `event_subtype_subtype` | string | `FD's` / `Bonds` / `NA` |
| `event_value` | float | Transaction amount |
| `balance` | float | Running balance |
| `ai_confidence` | float | 0.0–1.0 classification confidence |

---

## Supported Banks

Detection via keyword matching in statement text:

- HDFC Bank
- ICICI Bank
- State Bank of India (SBI)
- Axis Bank
- Kotak Mahindra Bank
- Yes Bank
- Punjab National Bank (PNB)
- Canara Bank
- Bank of Baroda (BOB)
- IndusInd Bank
- IDFC First Bank

---

## AI Classification

- Model: `gpt-4o-mini` (cost-efficient, fast)
- Input: `{ description, amount }` only — never raw PDF text
- Output: `{ event_type, event_subtype, event_subtype_subtype, confidence }`
- Concurrency: 5 parallel API calls (configurable)
- Fallback: defaults to `Expense / Any Expense / NA` on error

---

## PDF Parsing Strategy

1. **pdfplumber** — text extraction + table detection (primary)
2. **camelot lattice** — bordered/ruled tables
3. **camelot stream** — borderless tables
4. **Regex text fallback** — date + amount pattern matching

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27017` |
| `MONGO_DB_NAME` | Database name | `fingest` |
| `OPENAI_API_KEY` | OpenAI secret key | — |
| `MAX_UPLOAD_SIZE_MB` | Max file size in MB | `20` |
| `UPLOAD_DIR` | Local upload directory | `uploads` |
| `ALLOWED_ORIGINS` | CORS allowed origins | `http://localhost:3000` |
| `APP_ENV` | `development` / `production` | `development` |

---

## Stage 2 Roadmap

- Analytics dashboard (income/expense charts, trends)
- Multi-user authentication
- Statement de-duplication
- CSV export
- Transaction editing / correction UI
- Scheduled re-classification with improved models
