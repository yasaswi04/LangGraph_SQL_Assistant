# SQL Assistant

A **text-to-SQL** application that turns natural language questions into SQL and runs them against a telecom database. Built with **LangGraph** for agent orchestration, **FastAPI** for the backend, and **React** for the UI. Conversations and traces are stored in **MongoDB**.

---

## What You Can Do

- Ask questions in plain English (e.g. *"How many active customers do we have?"*)
- Get generated SQL, result tables, and a short analysis
- Browse conversation history and switch between chats
- Inspect **debug traces** (tools called, timing, LLM calls) for each answer
- Use either the **React** chat UI or the **Streamlit** UI

---

## Prerequisites

Before you start, make sure you have:

| Requirement | Purpose |
|-------------|---------|
| **Docker** and **Docker Compose** | Easiest way to run the app (backend, frontend, MongoDB) |
| **OpenAI API key** | Used by the LangGraph agent to generate SQL |
| *(Optional)* Python 3.10+, Node.js 18+ | Only if you run backend/frontend locally instead of Docker |

---

## Quick Start (Recommended: Docker)

This runs the React UI, FastAPI backend, and MongoDB in one go.

### Step 1: Clone the repository

```bash
git clone https://github.com/yasaswi04/LangGraph_SQL_Assistant.git
cd LangGraph_SQL_Assistant
```


### Step 2: Create your environment file

```bash
cp .env.example .env
```

Open `.env` in a text editor and set your OpenAI API key:

```bash
OPENAI_API_KEY=sk-your-actual-openai-api-key-here
```

Leave other values as-is unless you need to change them (e.g. MongoDB URL, model name).

### Step 3: Start everything with Docker Compose

```bash
docker-compose up --build
```

The first run will build images and pull MongoDB; this can take a few minutes.

When you see something like:

- `VITE ... ready` (frontend)
- `Uvicorn running on http://0.0.0.0:8000` (backend)
- MongoDB logs (database)

…the app is ready.

### Step 4: Open the app

In your browser go to:

**http://localhost:5173**

You should see the SQL Assistant chat interface. Try a question such as:

- *"How many active customers do we have?"*
- *"What are the top 5 plans by subscribers?"*

### Step 5: Stop the app

In the terminal where `docker-compose up` is running, press **Ctrl+C**. Then:

```bash
docker-compose down
```

---

## Running Without Docker (Local Setup)

Use this if you prefer not to use Docker or want to develop on the codebase.

### Step 1: Clone and go to the project folder

```bash
git clone https://github.com/yasaswi04/LangGraph_SQL_Assistant.git
cd LangGraph_SQL_Assistant
```

### Step 2: Python environment and dependencies

```bash
python -m venv .venv
```

- **Windows (PowerShell):**  
  `.\.venv\Scripts\Activate.ps1`
- **Windows (CMD):**  
  `\.venv\Scripts\activate.bat`
- **macOS/Linux:**  
  `source .venv/bin/activate`

Then:

```bash
pip install -r requirements.txt
```

### Step 3: Environment variables

```bash
cp .env.example .env
```

Edit `.env` and set:

```bash
OPENAI_API_KEY=sk-your-actual-openai-api-key-here
```

### Step 4: Start MongoDB (optional but recommended)

If you skip this, the app will use in-memory storage and conversation history will not persist after restart.

```bash
docker run -d -p 27017:27017 --name mongodb -v mongodb_data:/data/db mongo:latest
```

### Step 5: Start the backend

In a terminal (with the venv activated):

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

Leave this running.

### Step 6: Start the frontend

In a **second** terminal, from the project root:

```bash
cd frontend
npm install
npm run dev
```

### Step 7: Open the app

In your browser go to **http://localhost:5173**.

---

## Using the Streamlit UI Instead of React

If you prefer the Streamlit interface (no Node.js needed for the UI):

1. Complete **Step 1–4** from “Running Without Docker” (clone, venv, `pip install`, `.env`, optional MongoDB).
2. Start the backend in one terminal:
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   ```
3. In another terminal:
   ```bash
   streamlit run streamlit.py
   ```
4. Open the URL shown in the terminal (usually **http://localhost:8501**).

The Streamlit UI uses the same backend and MongoDB, so conversations and behavior are the same.

---

## Sample Questions to Try

The app uses a **telecom** demo database (customers, plans, usage, support tickets, etc.). You can ask things like:

- How many active customers do we have?
- What are the top 5 plans by subscribers?
- Show total revenue by month
- Which customers have the highest data usage?
- List high priority support tickets
- What is the average call duration?
- How many customers are on each plan type?

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key |
| `OPENAI_MODEL` | No | Model name (default: `gpt-4o`) |
| `MONGODB_URI` | No | MongoDB URL (default: `mongodb://localhost:27017`) |
| `DATABASE_PATH` | No | Path to SQLite DB (default: `database/telecom.db`) |
| `MAX_QUERY_LENGTH` | No | Max length of user query (default: 1000) |
| `MAX_RESULT_ROWS` | No | Max rows returned (default: 1000) |

---

## Project Structure

```
├── agents/              # LangGraph agent (orchestrator, tools, tracing)
├── backend/             # FastAPI API (main.py)
├── database/            # SQLite schema + seed data (telecom demo)
├── frontend/             # React + Vite UI
├── guardrails/           # Input/output validation (SQL safety, etc.)
├── metadata/             # Table/column metadata for the LLM
├── persistence/          # MongoDB conversation & trace storage
├── app.py                # Core logic used by FastAPI and Streamlit
├── streamlit.py         # Streamlit UI
├── docker-compose.yml    # Run app + MongoDB with Docker
├── requirements.txt     # Python dependencies
└── .env.example          # Template for .env
```

---

## API Overview (for developers)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/conversations` | GET | List conversations |
| `/conversations` | POST | Create conversation |
| `/conversations/{id}` | GET | Get one conversation |
| `/conversations/{id}` | DELETE | Delete conversation |
| `/query` | POST | Send natural language query, get SQL + results + analysis |
| `/traces/{id}` | GET | Get debug trace for a message |
| `/tables` | GET | List database tables |
| `/metadata` | GET | Get table metadata |

Example request body for `/query`:

```json
{
  "query": "How many active customers do we have?",
  "conversation_id": "optional-existing-conversation-id"
}
```

---

## Troubleshooting

**"No such container: mongodb"**  
You haven’t started MongoDB. Either run `docker-compose up` or start MongoDB with the `docker run` command from Step 4 in “Running Without Docker”.

**"Port 27017 is already allocated"**  
Another MongoDB (or container) is using that port. Stop it (`docker stop mongodb` or the other container name) or change the port in `.env` and your MongoDB URL.

**"npm is not recognized"**  
Node.js isn’t installed or isn’t on your PATH. Install Node.js from [nodejs.org](https://nodejs.org), or use Docker / the Streamlit UI so you don’t need npm.

**OpenAI errors (e.g. 401, rate limit)**  
Check that `OPENAI_API_KEY` in `.env` is correct and has credits. If you hit rate limits, wait a moment or use a different model in `OPENAI_MODEL`.

**Backend/frontend can’t connect**  
Ensure the backend is running on port 8000 and the frontend is using `http://localhost:8000` for API calls (this is the default in the repo).

---

## License

MIT License. Feel free to use and modify for your own projects.

---

## Contributing

If you want to contribute (e.g. fix a bug or add a feature):

1. Fork the repo.
2. Create a branch, make your changes, and add tests if relevant.
3. Open a Pull Request with a short description of what you did.

Thank you for trying SQL Assistant.
