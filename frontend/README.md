# Indexa frontend preview

A React/Vite frontend for the RAG Document Assistant. Account registration and login use the FastAPI authentication API. PDF uploads and streamed questions require the signed-in account. Dashboard analytics and the initial library entries are preview data because the backend does not expose a document-list or analytics endpoint.

## Requirements

- Node.js 20.19+ (the installed Node 24 runtime is compatible with current Vite)
- npm

## Run locally

```powershell
cd "C:\Users\DEVENDRA REDDY\Downloads\AI\frontend"
npm install
npm run dev
```

Vite prints a local URL, normally `http://127.0.0.1:5173`.

Before starting FastAPI, set `JWT_SECRET_KEY` to a unique value generated with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Reuse the same value across server restarts. The API stores accounts in `rag_assistant/data/auth.sqlite3` by default. For a direct frontend-to-backend connection, set `VITE_API_BASE_URL=http://127.0.0.1:8000` and add the frontend origin to `RAG_CORS_ORIGINS`.

Use HTTPS for production deployments. Local development uses HTTP on loopback.

Start the FastAPI backend from the project root in a separate terminal: `.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000`. The API listens at `http://127.0.0.1:8000`. Vite proxies `/api` requests to it during development, avoiding a backend CORS change. To target a different API URL, create `frontend/.env.local` with `VITE_API_BASE_URL=http://127.0.0.1:8000`.

## Build for production

```powershell
npm run build
npm run preview
```

The app includes Dashboard, AI Assistant, My Documents, Folders & Favorites, Chat History, Analytics, Export Center, My Profile, Settings, Admin Panel, and Login/Signup/Forgot Password screens. Authentication uses `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, and `POST /auth/logout`. Authenticated uploads use `POST /documents/upload`; authenticated questions stream from `POST /ask/stream`; health is checked with `GET /health`. Password recovery is unavailable until email delivery is configured. Folder and analytics controls remain frontend previews.
