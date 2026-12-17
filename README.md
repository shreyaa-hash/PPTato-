# PPTato

**PPTato** — *"Ideas in. Magic out."*

An AI-powered presentation creation and editing workspace.

> **Current Status:** Phases 1–13 implemented, with live Gemini/Atlas credentials requiring manual deployment verification.

## Frontend Design

PPTato uses a "Soft Modern Tech" light visual system: cloud-white and neutral surfaces, deep ink typography, subtle lavender selections, and muted-indigo actions. Shared design tokens and component patterns are defined in `frontend/src/index.css`.

## Technology Stack

- **Frontend:** React 19, Vite 6, TypeScript, Tailwind CSS v4, React Router, Lucide Icons
- **Backend:** Python 3.14, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`), `pwdlib[argon2]`, `PyJWT`, `PyMuPDF`, `python-docx`, `python-pptx`, `httpx`
- **Database:** MongoDB Atlas (`pymongo` async client + `dnspython` + `certifi`)
- **AI:** Google Gemini is the primary configurable provider behind the provider-independent `AIProvider` interface. Proxion remains supported.
- **Presentation Generation (Upcoming Phases):** `python-pptx`

---

## Project Structure

```text
PPTato/
├── .gitignore
├── README.md
├── backend/
│   ├── .env                  # Local environment variables (git-ignored)
│   ├── .env.example          # Environment template (safe to commit)
│   ├── .venv/                # Python virtual environment (git-ignored)
│   ├── requirements.txt      # Pinned Python 3.14-compatible dependencies
│   └── app/
│       ├── __init__.py
│       ├── main.py           # FastAPI app factory, CORS, and lifespan hooks
│       ├── api/
│       │   ├── __init__.py
│       │   ├── router.py     # Top-level /api router
│       │   └── routes/
│       │       ├── __init__.py
│       │       └── health.py # /api/health and /api/health/db endpoints
│       ├── core/
│       │   ├── __init__.py
│       │   └── config.py     # Pydantic Settings configuration loader
│       ├── db/
│       │   ├── __init__.py
│       │   └── mongodb.py    # MongoDB Atlas AsyncMongoClient manager
│       └── schemas/
│           ├── __init__.py
│           └── health.py     # Health & DB verification response models
└── frontend/
    ├── .env                  # Local frontend env overrides (git-ignored)
    ├── .env.example          # Frontend environment template
    ├── .gitignore
    ├── index.html
    ├── package.json
    ├── tsconfig.json
    ├── tsconfig.app.json
    ├── tsconfig.node.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx           # Phase 1 foundation status & connectivity check UI
        ├── index.css         # Tailwind CSS v4 entry
        ├── main.tsx
        ├── config/
        │   └── env.ts        # Typed Vite environment config
        ├── services/
        │   └── api.ts        # Backend health & DB verification API client
        └── types/
            └── health.ts     # TypeScript response interfaces
```

---

## Prerequisites

- **Python:** 3.14+
- **Node.js:** 20.18+ (npm 10+)
- **MongoDB Atlas:** An existing Atlas cluster and connection string (`mongodb+srv://...`)

---

## Setup & Running (Windows PowerShell)

Frontend and backend are independent and can be set up and started in separate PowerShell terminals.

### 1. Backend Setup & Run

```powershell
cd C:\PPTato\backend

# Create virtual environment (if not already created)
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Create .env from template if needed, then set MONGODB_URI
Copy-Item .env.example .env -ErrorAction SilentlyContinue
```

Edit `backend\.env` and add your MongoDB Atlas connection string and a JWT secret key:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/?retryWrites=true&w=majority
MONGODB_DB_NAME=pptato
JWT_SECRET_KEY=<generate-with-secrets.token_urlsafe(48)>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Generate a secure `JWT_SECRET_KEY` in PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Start the FastAPI development server:

```powershell
cd C:\PPTato\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup & Run

Open a second PowerShell terminal:

```powershell
cd C:\PPTato\frontend

# Install Node dependencies
npm install

# Create .env from template if needed
Copy-Item .env.example .env -ErrorAction SilentlyContinue

# Start Vite development server
npm run dev
```

- Frontend URL: `http://localhost:5173`
- Backend API URL: `http://127.0.0.1:8000`
- Interactive API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

---

## API Verification Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API metadata and available endpoint links |
| `GET` | `/api/health` | Backend health check (`200 OK`) |
| `GET` | `/api/health/db` | Pings MongoDB Atlas (`200 OK` if connected, `503` if unconfigured/unreachable) |
| `POST` | `/api/auth/signup` | Register a new user and return a JWT access token |
| `POST` | `/api/auth/login` | Authenticate user credentials and return a JWT access token |
| `GET` | `/api/auth/me` | Return the currently authenticated user (Bearer JWT required) |
| `POST` | `/api/auth/logout` | Revoke the active JWT access token |
| `POST` | `/api/projects/` | Create a new draft presentation project |
| `GET` | `/api/projects/` | List logged-in user's projects (sorted by `updated_at` desc) |
| `GET` | `/api/projects/{project_id}` | Retrieve a single owned project |
| `PATCH` | `/api/projects/{project_id}` | Rename or update an owned project |
| `POST` | `/api/projects/{project_id}/duplicate` | Duplicate an owned project into a new record |
| `DELETE` | `/api/projects/{project_id}` | Delete an owned project and its uploaded documents |
| `POST` | `/api/projects/{project_id}/documents` | Upload a PDF, DOCX, or PPTX file and extract text |
| `GET` | `/api/projects/{project_id}/documents` | List documents in an owned project |
| `GET` | `/api/projects/{project_id}/documents/{document_id}` | Get document metadata and extraction status |
| `GET` | `/api/projects/{project_id}/documents/{document_id}/content` | Retrieve extracted document text |
| `DELETE` | `/api/projects/{project_id}/documents/{document_id}` | Delete document metadata and stored file |
| `GET` | `/api/ai/status` | Check active AI provider configuration & reachability |
| `POST` | `/api/projects/{project_id}/documents/{document_id}/summarize` | Summarize extracted document text via AI |
| `POST` | `/api/projects/{project_id}/documents/{document_id}/analyze` | Analyze document subject, sections, facts & concepts |
| `POST` | `/api/projects/{project_id}/generate` | Generate and save a structured presentation (`201`) |
| `GET` | `/api/projects/{project_id}/presentation` | Retrieve saved presentation for an owned project |
| `POST` | `/api/projects/{project_id}/presentation/regenerate` | Regenerate slides while preserving previous deck on failure |
| `PUT` | `/api/projects/{project_id}/presentation` | Save edited slides, theme, layout & elements (with revision guard) |
| `POST` | `/api/projects/{project_id}/presentation/slides` | Add a new slide to the presentation |
| `PATCH` | `/api/projects/{project_id}/presentation/slides/reorder` | Reorder slides by slide IDs |
| `DELETE` | `/api/projects/{project_id}/presentation/slides/{slide_id}` | Delete a slide from the presentation |
| `POST` | `/api/projects/{project_id}/presentation/export/pptx` | Export saved presentation as editable PowerPoint (`.pptx`) |
| `POST` | `/api/projects/{project_id}/presentation/export/pdf` | Export saved presentation as 16:9 PDF (`.pdf`) |
| `POST` | `/api/projects/{project_id}/presentation/assistant/chat` | Context-aware AI assistant chat with optional edit proposals |
| `POST` | `/api/projects/{project_id}/presentation/assistant/suggest` | Targeted AI actions (improve, rewrite, expand, shorten, review) |
| `GET` | `/api/projects/{project_id}/deliverables` | List saved deliverables for a project |
| `POST` | `/api/projects/{project_id}/deliverables/generate` | Generate Speaker Notes, Handouts, Reports, or Quizzes |
| `PATCH` | `/api/projects/{project_id}/deliverables/{deliverable_id}` | Edit saved deliverable content |
| `POST` | `/api/projects/{project_id}/deliverables/{deliverable_id}/regenerate` | Regenerate deliverable while preserving previous on failure |
| `DELETE` | `/api/projects/{project_id}/deliverables/{deliverable_id}` | Delete a saved deliverable |
| `POST` | `/api/projects/{project_id}/deliverables/{deliverable_id}/export/{format}` | Export deliverable to `pdf` or `docx` |
| `POST` | `/api/ai/slides/generate-json` | Reusable structured slide JSON generation |

Run backend tests:

```powershell
cd C:\PPTato\backend
.\.venv\Scripts\python.exe -m pytest -v
```

Verify from PowerShell while the backend is running:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health/db"
```

---

## Security Notes

- Never commit `.env` files, API keys, or MongoDB Atlas credentials.
- `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `.venv/`, `node_modules/`, `dist/`, and generated artifacts.

## Product Features

- Smart source documents with tags, groups, immutable version history, SHA-256 hashes and dependency tracking.
- FlowSync synchronization runs with impact analysis, approval, snapshots and rollback.
- Reusable workflows with ordered steps, execution history, retry and cancellation.
- Project sharing with owner/editor/viewer roles.
- Project and slide comments, resolution, and activity history.
- Usage tracking, current-month totals, operation categories and configurable demo limits.
- Gemini primary-provider configuration; manual editing and exports remain available when AI is unavailable.

## Frontend Checks

```powershell
cd C:\PPTato\frontend
npm run typecheck
npm run test
npm run build
```

## Production Preparation

Use `.env.example` as a safe variable reference only. Create a real environment secret file outside source control and configure:

- `ENVIRONMENT=production`
- `DEBUG=false`
- production `CORS_ORIGINS`
- MongoDB Atlas URI and database name
- strong `JWT_SECRET_KEY`
- Gemini key and a configurable Gemini model
- optional `USAGE_MONTHLY_AI_LIMIT` and `USAGE_MONTHLY_EXPORT_LIMIT`

Deploy FastAPI behind HTTPS, deploy the Vite `dist` directory to a static host/CDN, and use persistent storage for uploaded source files. Verify:

- `GET /api/health`
- `GET /api/health/db`
- `GET /api/ai/status`

Never commit `.env`, MongoDB credentials, JWT secrets or Gemini API keys.
