# TaskFlow

A full-stack task and review workflow tracker. Users register, log in and manage tasks that move through a
review workflow (to do, in progress, in review, done). A reviewer can approve a task or send it back with a
required note.

**Live demo:** https://taskflow-livid-beta.vercel.app
**API docs:** https://onrender.com

## Tech stack

- Frontend: React 18 (Vite), JavaScript, HTML, CSS
- Backend: Python, FastAPI, REST API, Pydantic
- Database: SQL through SQLAlchemy (SQLite locally, PostgreSQL in production)
- Auth: JWT access tokens, Argon2 password hashing
- Testing and CI: pytest, GitHub Actions

## Features

- Register and log in with email and password
- Create, view, filter, search, page through and delete tasks
- Review workflow with enforced status rules (the backend rejects invalid moves)
- A note is required when a task is sent back from review
- Dashboard with a count of tasks per status
- Each user can only see and change their own tasks

## Project structure

```
backend/
  app/
    main.py          app setup, CORS, routers
    database.py     engine and session
    models.py       SQLAlchemy tables (User, Task)
    schemas.py      Pydantic request and response models
    security.py     password hashing and JWT helpers
    deps.py         current-user dependency
    routers/        auth.py and tasks.py
  tests/            pytest tests
frontend/
  src/
    api.js          all calls to the backend
    App.jsx         login state
    components/     AuthForm, Dashboard, TaskForm, TaskCard
```

## API

| Method | Path | What it does |
| --- | --- | --- |
| POST | /auth/register | Create an account |
| POST | /auth/login | Get a JWT access token |
| GET | /auth/me | Current user |
| GET | /tasks | List tasks (query: status, q, page, page_size) |
| POST | /tasks | Create a task |
| GET | /tasks/stats | Count of tasks per status |
| GET | /tasks/{id} | Get one task |
| PATCH | /tasks/{id} | Edit title, description or priority |
| PATCH | /tasks/{id}/status | Move a task through the workflow |
| DELETE | /tasks/{id} | Delete a task |

Allowed status moves: todo to in_progress; in_progress to in_review or todo; in_review to done, or back to
in_progress with a review note.

## Run it locally

• Prerequisites: Python 3.10+ and Node 18+.
• Backend: Navigate to backend, set up a virtual environment, install dependencies from requirements.txt, configure .env (with SECRET_KEY), and launch via uvicorn app.main:app --reload (running at http://localhost:8000, docs at /docs).
• Frontend: In a second terminal, navigate to frontend, install packages via npm install, set up .env, and run npm run dev (http://localhost:5173).
• Tests: Run pytest -v inside the backend directory.

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then edit SECRET_KEY
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000 and the interactive docs are at http://localhost:8000/docs.

Frontend (in a second terminal):

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:5173.

Run the tests:

```bash
cd backend
pytest -v
```

## Deploy

Backend on Render (option A, using the included render.yaml): in Render choose New, then Blueprint, and
select this repo. Enter `CORS_ORIGINS` when asked.

Backend on Render (option B, manual):

1. Create a PostgreSQL database on Render and copy its Internal Database URL.
2. Create a Web Service from this repo with root directory `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Environment variables: `SECRET_KEY` (a long random string), `DATABASE_URL` (the database URL),
   `CORS_ORIGINS` (your frontend URL, for example https://taskflow.vercel.app), and `PYTHON_VERSION` set to `3.12.7`.

Frontend on Vercel (or Netlify):

1. Import this repo with root directory `frontend`. The framework is detected as Vite.
2. Add the environment variable `VITE_API_URL` set to your Render backend URL.
3. Deploy, then put the Vercel URL into `CORS_ORIGINS` on Render and redeploy the backend.

Free hosting tiers can sleep when unused, so the first request after a break may take about a minute.

## What I would add next

- Refresh tokens and logout on the server side
- Database migrations with Alembic instead of creating tables at startup
- Role-based reviewers so one user can review another user's task
- Frontend tests
