# PPTato Development Context

## Product Vision

PPTato is a portfolio-quality AI presentation workspace: “Ideas in. Magic out.” It combines document ingestion, presentation generation, a slide editor, deliverable generation, source synchronization, collaboration, reusable workflows, usage visibility, and exports in one responsive React/FastAPI application.

## Completed Phases

- Phases 1–9: foundation, authentication, MongoDB, projects, documents, presentation generation/editing/export, AI assistant, and Deliverable Studio.
- Phase 10: Smart Source Library version history and metadata, FlowSync synchronization runs and snapshots, and reusable workflow definitions/runs.
- Phase 11: project collaborators, owner/editor/viewer roles, comments, resolved feedback, and chronological project activity.
- Phase 12: usage event tracking, usage dashboard, monthly configurable demo limits, and Gemini/provider status messaging.
- Phase 13: CORS/environment production configuration, safer status/error handling, test/build preparation, and deployment documentation.

## Frontend Visual System

- Final identity: Soft Modern Tech.
- Brand palette: Cloud White `#F7F8FC`, Pure White `#FFFFFF`, Soft Lavender `#EDEBFA`, Mist Lilac `#DCD8F4`, Muted Indigo `#7772C8`, Deep Ink `#29283A`.
- Supporting: secondary text `#777786`, border `#E7E8F0`, subtle pink `#F4EAF4`, success `#36866A`, warning `#C58B45`, error `#CF5E6C`.
- The interface remains predominantly neutral white/cloud; lavender is reserved for selection, AI accents and small informational surfaces.
- Primary font: Inter, with Manrope available as an optional heading face.
- Shared tokens live in `frontend/src/index.css`.
- Cards use 10–12px radius, inputs/buttons use 8–10px radius, with 4px/8px spacing and restrained 150–200ms transitions.
- Shared workspace shell: [DashboardLayout.tsx](/C:/PPTato/frontend/src/components/dashboard/DashboardLayout.tsx).
- Redesigned areas: landing, auth, dashboard, project workspace, source documents, deliverables, presentation editor, assistant, collaboration, activity, FlowSync, workflows, usage, and system status.

## Architecture

- Frontend: React 19, Vite 6, TypeScript, Tailwind CSS v4, React Router.
- Backend: Python, FastAPI, Pydantic 2, Pydantic Settings, PyMongo async.
- Database: MongoDB Atlas.
- Authentication: JWT bearer tokens, revoked-token logout, Argon2 password hashing.
- AI: provider-independent `AIProvider` interface. Gemini is the primary provider; Proxion remains supported.
- Documents: PyMuPDF, python-docx, python-pptx.
- Storage: local persisted upload directory. Production deployments must provide persistent storage.

## Frontend Structure

- `frontend/src/App.tsx`: application routes.
- `frontend/src/pages/`: landing, auth, dashboard, project workspace, status, and usage/workflows pages.
- `frontend/src/components/editor/`: presentation editor and toolbar.
- `frontend/src/components/presentation/`: generation and preview.
- `frontend/src/components/documents/`: upload, text, and AI insight UI.
- `frontend/src/components/deliverables/`: Deliverable Studio.
- `frontend/src/components/projects/`: project cards/modals/collaboration.
- `frontend/src/context/AuthContext.tsx`: JWT session state.
- `frontend/src/services/api.ts`: authenticated API client.
- `frontend/src/types/`: API response and payload types.

## Backend Structure

- `backend/app/main.py`: app factory, CORS, lifecycle.
- `backend/app/api/router.py`: route aggregation.
- `backend/app/api/routes/`: HTTP endpoints.
- `backend/app/api/dependencies/`: repository and service providers.
- `backend/app/core/config.py`: environment settings.
- `backend/app/core/security.py`: JWT and password utilities.
- `backend/app/db/mongodb.py`: MongoDB lifecycle/index initialization.
- `backend/app/db/repositories/`: MongoDB persistence.
- `backend/app/services/ai/`: provider abstraction and Gemini/Proxion implementations.
- `backend/app/services/`: presentation, deliverable, extraction, and storage logic.
- `backend/app/schemas/`: Pydantic API contracts.

## Database Collections and Relationships

- `users`: registered accounts and password hashes.
- `revoked_tokens`: logout/jti revocation records.
- `projects`: project owner, metadata, and status.
- `project_collaborators`: project/email/share role (`owner`, `editor`, `viewer`).
- `project_comments`: project and optional slide comments/replies.
- `project_activity`: sharing, editing, comments, export and synchronization activity.
- `documents`: current source metadata and extracted text.
- `document_versions`: immutable source version snapshots.
- `presentations`: saved deck, slides, source references and generation settings.
- `deliverables`: speaker notes, handouts, reports and quizzes.
- `flowsync_runs`: impact analysis, approval state, snapshots and completion/rollback status.
- `workflow_definitions`: reusable workflow steps.
- `workflow_runs`: workflow run claims, partial step results, status and history.
- `usage_events`: timestamped AI/export operation records.

Relationships use string project/document/presentation/deliverable IDs. Historical source files are stored separately and are not overwritten.

## Gemini Provider

- Implementation: `backend/app/services/ai/gemini_provider.py`.
- Interface: `backend/app/services/ai/base.py`.
- Factory: `backend/app/services/ai/factory.py`.
- Official Gemini REST API via `generateContent`.
- System instructions, user/assistant turns, JSON response text, usage metadata, timeouts and retry/backoff are supported.
- Default model is configurable and should be a stable Google AI Studio Free Tier-eligible model.
- Gemini never silently falls back to a paid provider.

## Authorization

- Owner: full project control.
- Editor: edit/view/perform permitted project operations and add comments.
- Viewer: read permitted project data and feedback.
- Every collaboration/comment/activity/FlowSync route validates project access.
- Existing owner-scoped document/presentation/export routes preserve owner isolation; shared editors/viewers require the project access integration at the remaining route surfaces.

## FlowSync Design

1. A source document version change creates a pending run.
2. The run records verified/suggested slide, presentation and deliverable impacts.
3. Explicit approval selects proposed updates.
4. Applying marks the run complete and stores a snapshot.
5. Completed runs can be rolled back through snapshot metadata.
6. Legacy or uncertain relationships are marked suggested, never verified.

## Workflow Design

- Definitions contain ordered existing capability steps.
- Runs use MongoDB-backed status fields and duplicate-run checks.
- Successful steps remain completed while failed steps can be retried.
- Cancellation is limited to pending/running runs.
- Workflow execute/retry APIs preserve partial step results.

## Usage and Limits

- Usage events record presentation, assistant, document analysis, deliverable and export operations.
- Monthly limits are optional and configured by environment variable. `0` means no limit.
- AI and export quotas are enforced server-side.
- Gemini quota failures are understandable provider errors; manual editing/export remains available.

## Environment Variable Names

Application: `APP_NAME`, `APP_VERSION`, `ENVIRONMENT`, `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS`.

Database/auth: `MONGODB_URI`, `MONGODB_DB_NAME`, `MONGODB_SERVER_SELECTION_TIMEOUT_MS`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`.

AI: `AI_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_API_BASE_URL`, `PROXION_API_KEY`, `PROXION_MODEL`, `PROXION_API_BASE_URL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_GENERATION_TIMEOUT_SECONDS`, `AI_MAX_RETRIES`.

Demo limits: `USAGE_MONTHLY_AI_LIMIT`, `USAGE_MONTHLY_EXPORT_LIMIT`.

## Local Commands

Backend:

```powershell
cd C:\PPTato\backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd C:\PPTato\frontend
npm install
npm run typecheck
npm run test
npm run build
npm run dev
```

## Production Deployment

- Do not commit `.env`, credentials or uploaded user files.
- Deploy FastAPI with HTTPS and a production CORS allowlist.
- Deploy the Vite build to a static host or CDN.
- Configure MongoDB Atlas network access, database user, TLS and collection indexes.
- Use persistent volume/object storage for `UPLOAD_DIR` in container hosting.
- Set `ENVIRONMENT=production`, `DEBUG=false`, and a strong JWT secret.
- Configure Gemini credentials and the chosen Free Tier-compatible model.
- Verify `/api/health` and `/api/health/db`.
- Rotate any credentials previously exposed or committed.

## Known Limitations and Manual Checks

- Workflow execution invokes existing presentation, deliverable and assistant services when project/source context is available.
- FlowSync stores approval, impact and snapshot state and supports completed-run rollback; live selective AI replacement requires manual review in the target deployment.
- Existing owner-only editor/export routes should be rechecked before granting shared-editor access to every historical route.
- Live Gemini/Atlas behavior requires real credentials and network verification.
- Verify MongoDB indexes and persistent uploads in the target deployment.

## Frontend Redesign Verification

- Centralized palette and radius tokens are in `frontend/src/index.css`.
- Landing, auth, dashboard shell, project workspace surfaces, editor shell, source, deliverable, collaboration, workflow, and settings surfaces use the Soft Modern Tech design system.
- `npm run test`: passed.
- `npm run build`: passed.
- Landing and login pages were visually inspected in the browser.

## Public Landing Page — Creative Tech

- The public landing page uses a product-led Creative Tech presentation of PPTato while keeping the wider application on the approved Soft Modern Tech palette: Cloud White and white surfaces, Deep Ink headings, Muted Indigo actions, and restrained lavender details.
- The hero presents the requested headline and workspace messaging beside a React-built sample editor. Its slide thumbnails are selectable and update the canvas; the assistant panel, roadmap/title cards, chart, formatting inspector, export controls, and small Tato detail are representative marketing content only.
- Below the hero, the page introduces the idea-to-deck workflow, a larger slide editing preview, an assistant conversation example, speaker notes/handouts/reports/quizzes/export previews, and a final signup/dashboard CTA.
- Inter is loaded as the primary font. Section reveals use IntersectionObserver and restrained transitions; the layered hero details float subtly. Reduced-motion preferences disable animations and preserve visible content.
- The landing-specific styles are isolated in `frontend/src/pages/landing.css`. The sample editor lives in `frontend/src/components/landing/ProductShowcase.tsx`; the page composition is in `frontend/src/pages/LandingPage.tsx`. The shared navbar now has an accessible mobile menu and the footer links to existing public routes/sections. No dashboard, real editor, backend, database, or authentication implementation was changed for this landing page task.
- Files changed for this landing page implementation: `frontend/index.html`, `frontend/src/components/Navbar.tsx`, `frontend/src/components/Footer.tsx`, `frontend/src/components/landing/ProductShowcase.tsx`, `frontend/src/pages/LandingPage.tsx`, `frontend/src/pages/landing.css`, and `context.md`.
- Verification: `npm run test`, `npm run typecheck`, and `npm run build` passed. Browser checks covered desktop/tablet/mobile layouts (no horizontal overflow at 1440/768/390 CSS-pixel viewport widths), slide selection, the mobile menu, and Features/Login/Get Started/System Status navigation. Browser rendering was visually inspected at desktop, tablet, and mobile sizes.
