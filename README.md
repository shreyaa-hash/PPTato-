# PPTato 🥔

<p align="center">
  <strong>Ideas in. Magic out.</strong><br/>
  An AI-powered workspace to turn prompts, documents, and rough ideas into editable presentations.
</p>

<p align="center">
  <a href="https://pp-tato.vercel.app/"><strong>🌐 Live App</strong></a>
  &nbsp;•&nbsp;
  <a href="https://pptato.onrender.com/docs"><strong>📚 API Docss</strong></a>
  &nbsp;•&nbsp;
  <a href="https://pptato.onrender.com/api/health"><strong>⚡ API Health</strong></a>
  &nbsp;•&nbsp;
  <a href="https://github.com/shreyaa-hash/PPTato-"><strong>💻 Source Code</strong></a>
</p>

<p align="center">
  <img alt="React" src="https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white"/>
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white"/>
  <img alt="Vite" src="https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white"/>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white"/>
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white"/>
  <img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white"/>
  <img alt="AI" src="https://img.shields.io/badge/AI-Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white"/>
  <img alt="Deployment" src="https://img.shields.io/badge/Deployment-Vercel%20%2B%20Render-black"/>
</p>

---

## ✨ What is PPTato?

PPTato is a full-stack AI presentation workspace built to make the journey from an idea to a polished deck easier. Start with a prompt or source document, generate a structured presentation, refine it in an editor, and prepare supporting materials—all in one place.

Unlike a one-shot slide generator, PPTato brings together AI-assisted creation and a workspace for editing, organizing, collaborating on, and exporting presentation projects.

**Try it live:** [pp-tato.vercel.app](https://pp-tato.vercel.app/)

> **Deployment note:** The live API is hosted on Render's free instance, which may spin down after inactivity. The first request after a period of inactivity can take longer while the service wakes up.

## 🚀 Features

### Create and edit presentations
- Generate presentation drafts from a text prompt.
- Upload source documents and extract content for presentation workflows.
- Work with structured slides in an editor with slide selection, layouts, themes, and editable elements.
- Add, reorder, and remove slides.
- Save changes with editor autosave and revision-aware updates.
- Export presentations as editable PowerPoint (.pptx) or PDF.

### AI assistance
- Use a project-aware AI assistant to ask questions and request targeted slide improvements.
- Summarize and analyze extracted source documents.
- Generate structured slide content through the AI provider layer.
- Google Gemini is the configured primary AI provider; provider configuration is kept separate from presentation workflows.

### Deliverable Studio
Generate and manage supporting materials for a presentation:
- Speaker notes
- Handouts
- Reports
- Quizzes

Deliverables can be edited, regenerated, and exported in supported formats (PDF/DOCX, depending on deliverable workflow).

### Project organization and collaboration
- Create, rename, duplicate, and manage presentation projects.
- Share projects with owner, editor, and viewer roles.
- Add project and slide comments, resolve feedback, and review project activity.

### Source management and workflows
- Keep source document versions and review their history.
- Use FlowSync to inspect source changes, review potential impacts, approve updates, and manage snapshots/rollback.
- Define reusable workflows, inspect execution history, retry failed runs, and cancel eligible runs.

### Usage visibility
- Track AI and export activity.
- View monthly usage totals.
- Configure optional monthly demo limits through backend environment variables.

## 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite 6, Tailwind CSS v4, React Router |
| Backend | Python 3.14, FastAPI, Uvicorn, Pydantic v2 |
| Database | MongoDB Atlas, PyMongo async client |
| Authentication | JWT access tokens, Argon2 password hashing |
| AI | Google Gemini through a provider-independent AI interface |
| Document processing | PyMuPDF, python-docx, python-pptx |
| Deployment | Vercel (frontend), Render (backend) |

## 🏗️ Architecture

```text
                    ┌───────────────────────────┐
                    │       React + Vite        │
                    │       Vercel Hosting      │
                    └─────────────┬─────────────┘
                                  │ HTTPS / REST
                                  ▼
                    ┌───────────────────────────┐
                    │       FastAPI API         │
                    │       Render Hosting     │
                    └───────┬───────────┬───────┘
                            │           │
                  ┌─────────▼───┐   ┌───▼────────────────┐
                  │ MongoDB     │   │ Google Gemini API  │
                  │ Atlas       │   │ AI generation      │
                  └─────────────┘   └────────────────────┘
```

The frontend communicates with the backend through the configured `VITE_API_BASE_URL`. The backend owns authentication, project data, document processing, AI-provider calls, collaboration, workflows, and exports.

## 📁 Repository Structure

```text
PPTato-/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes, dependencies, and router
│   │   ├── core/         # Settings, security, and configuration
│   │   ├── db/           # MongoDB connection and repositories
│   │   ├── schemas/      # Pydantic request/response models
│   │   └── services/     # AI, presentation, documents, exports, workflows
│   ├── tests/            # Backend tests
│   ├── .env.example      # Backend environment template
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # Reusable UI and workspace components
│   │   ├── context/      # Authentication/session state
│   │   ├── pages/        # Application pages
│   │   ├── services/     # Backend API client
│   │   └── types/        # TypeScript types
│   ├── .env.example      # Frontend environment template
│   └── package.json
├── context.md            # Development and architecture context
└── README.md
```

## ⚙️ Run Locally

### Prerequisites
- Python 3.14+
- Node.js 20.18+ and npm 10+
- A MongoDB Atlas cluster
- A Google Gemini API key for AI-powered features

### 1. Clone the repository

```powershell
git clone https://github.com/shreyaa-hash/PPTato-.git
cd PPTato-
```

### 2. Configure the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and configure your own values. At minimum, set:

```dotenv
ENVIRONMENT=development
DEBUG=true
MONGODB_URI=your_mongodb_atlas_connection_string
MONGODB_DB_NAME=pptato
JWT_SECRET_KEY=your_generated_secret
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
CORS_ORIGINS=http://localhost:5173
```

Generate a strong JWT secret locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Start the backend from the `backend` directory:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is available at `http://127.0.0.1:8000` and interactive docs at `http://127.0.0.1:8000/docs`.

### 3. Configure the frontend

Open a second terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

Set the frontend API URL in `frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_AI_GENERATION_TIMEOUT_MS=210000
```

Start the Vite development server:

```powershell
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

## 🔐 Environment Variables

### Backend

| Variable | Purpose |
|---|---|
| `APP_NAME`, `APP_VERSION` | API metadata |
| `ENVIRONMENT`, `DEBUG` | Runtime environment and debug mode |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `MONGODB_URI`, `MONGODB_DB_NAME` | MongoDB Atlas connection and database |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM` | Token signing configuration |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `AI_PROVIDER` | Active provider: `gemini`, `proxion`, or `ollama` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini credentials and model |
| `AI_TIMEOUT_SECONDS`, `AI_GENERATION_TIMEOUT_SECONDS` | AI request timeouts |
| `UPLOAD_DIR` | Local upload directory |
| `MAX_UPLOAD_SIZE_MB` | Maximum source upload size |
| `USAGE_MONTHLY_AI_LIMIT`, `USAGE_MONTHLY_EXPORT_LIMIT` | Optional monthly limits; `0` disables a limit |

See [backend/.env.example](backend/.env.example) for the complete template.

### Frontend

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Public base URL of the FastAPI backend |
| `VITE_AI_GENERATION_TIMEOUT_MS` | Frontend AI generation timeout |

See [frontend/.env.example](frontend/.env.example) for the template.

**Never put API keys, database credentials, or other secrets in frontend `VITE_*` variables.** Vite variables are bundled into client-side code and are visible to users.

## 🧪 Checks

Run backend tests:

```powershell
cd backend
python -m pytest -q
```

Run frontend checks:

```powershell
cd frontend
npm run typecheck
npm run test
npm run build
```

The frontend `test` script currently runs the TypeScript type-check command.

## 🌍 Live Deployment

| Service | URL |
|---|---|
| PPTato frontend | [https://pp-tato.vercel.app](https://pp-tato.vercel.app/) |
| Backend API | [https://pptato.onrender.com](https://pptato.onrender.com/) |
| Interactive API docs | [https://pptato.onrender.com/docs](https://pptato.onrender.com/docs) |
| Backend health | [https://pptato.onrender.com/api/health](https://pptato.onrender.com/api/health) |
| Database health | [https://pptato.onrender.com/api/health/db](https://pptato.onrender.com/api/health/db) |

For a production deployment, configure the backend's `CORS_ORIGINS` to include the exact frontend origin and configure `VITE_API_BASE_URL` in Vercel to point to the deployed backend.

**Hosting considerations:** Render free services can spin down when inactive. Their local filesystem is not persistent across all restarts/redeployments, so configure a persistent disk or external object storage before relying on long-term retention of uploaded source files. Check the database health endpoint and test the complete sign-up, generation, editing, and export flow after deployment.

## 🎨 Design Direction

PPTato uses a **Soft Modern Tech** visual system: clean white and cloud-white surfaces, deep-ink typography, muted indigo actions, and restrained lavender accents. The goal is a calm, focused creative workspace that feels polished without distracting from the slides being created.

## 🗺️ Future Improvements

- Durable object storage for uploaded source documents.
- Further production hardening and end-to-end monitoring.
- Expanded collaboration and workflow capabilities.
- Continued improvements to presentation generation and editing.

## 🔒 Security

- Keep real `.env` files out of version control.
- Never commit MongoDB credentials, JWT secrets, or AI API keys.
- Use separate production secrets and rotate any credentials that may have been exposed.
- Use HTTPS and restrict CORS to trusted frontend origins.
- Use sample or non-sensitive content when testing third-party AI services.

---

<p align="center">
  Built with curiosity, code, and a little potato magic. 🥔
  <br/>
  <strong>PPTato — Ideas in. Magic out.</strong>
</p>
