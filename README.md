# Codebase Intelligence

Ask questions about any public GitHub repository in plain English and get answers with the source files that were used.

> **Status:** working prototype, in active development.

## The problem

Opening an unfamiliar codebase is slow. You have to find the entry point, trace the files, and guess where things live. This tool loads a GitHub repository, indexes its code, and lets you ask questions like *"Where is backpropagation implemented?"* and get a short answer that points to the files it came from.

## Features

- **Login** with Google (OAuth) and JWT-protected API routes
- **Add a repository** by GitHub URL; the backend fetches its code files through the GitHub API
- **Embeddings:** code is embedded and the vectors are stored in PostgreSQL
- **Question answering (RAG):** the question is embedded, the 5 most similar chunks are retrieved, and Gemini answers using only that context
- **Source citations** showing which files were retrieved for each answer
- **AI code review:** a `/repos/{id}/scan` endpoint that reviews the first 10 files and returns feedback
- **Chat history** saved in the database
- **Resilient AI calls:** retries and automatic fallback to other Gemini models when a model is overloaded

## How it works

```
GitHub URL -> fetch files (GitHub API) -> store chunks in PostgreSQL
           -> create embeddings (Gemini) -> save vectors

Question -> embed question -> find 5 most similar chunks
         -> build prompt with those chunks -> Gemini answers
         -> return answer + source files
```

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, FastAPI, SQLModel |
| Database | PostgreSQL |
| AI | Google Gemini (embeddings and answer generation) |
| Auth | Google OAuth, JWT, bcrypt password hashing |
| Frontend | React |
| Data source | GitHub REST API |

## Project structure

```
codebase-intelligence/
├── main.py              # FastAPI app, middleware, routers
├── database.py          # database engine and session
├── models.py            # tables: users, repositories, code chunks, chat messages
├── auth.py              # password hashing and JWT helpers
├── auth_oauth.py        # Google OAuth routes
├── oauth.py             # OAuth client setup
├── github_fetcher.py    # downloads repo files from GitHub
├── embeddings.py        # embeddings and similarity search
├── routers/
│   ├── auth.py          # signup and login routes
│   ├── repos.py         # add repo, create embeddings
│   └── chat.py          # question answering and AI code review
├── frontend/            # React app
└── requirements.txt
```

## Getting started

### Requirements

- Python 3.11
- Node.js and npm
- PostgreSQL
- A Gemini API key
- A Google OAuth client (client ID and secret)
- A GitHub personal access token (read-only access to public repositories is enough)

### 1. Clone and install

```bash
git clone https://github.com/Mahil20/codebase-intelligence.git
cd codebase-intelligence
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
```

### 2. Create a `.env` file in the project root

```
SECRET_KEY=a_long_random_string
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/DBNAME
GEMINI_API_KEY=your_gemini_key
GITHUB_TOKEN=your_github_token
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
```

The `.env` file is listed in `.gitignore` and is never committed.

### 3. Run the backend

```bash
uvicorn main:app --reload
```

API docs are available at http://127.0.0.1:8000/docs

### 4. Run the frontend (in a second terminal)

```bash
cd frontend
npm install
npm start
```

Open http://localhost:3000

## Evaluation (first round)

The tool was tested on [karpathy/micrograd](https://github.com/karpathy/micrograd) with 6 questions. Each answer was checked by hand against the repository.

| # | Question | Result | Notes |
|---|---|---|---|
| 1 | Which class stores a value and its gradient? | Correct | `Value` in `engine.py` |
| 2 | Where is backpropagation implemented? | Partial | Right file, but missed the main `backward` method |
| 3 | Which file defines the network layers? | Correct | `nn.py` |
| 4 | What does the `Neuron` class do? | Correct | |
| 5 | How is ReLU implemented? | Partial | Right behavior, but cited `nn.py`; the code is in `engine.py` |
| 6 | How does this project handle user payments? (not in the repo) | Correct | Said it is not in the code instead of inventing an answer |

**Result: 4 of 6 fully correct, 2 partially correct (about 83% with partial credit).**

The test set is small, so this is an early signal, not a benchmark.

**Likely cause of the two partial answers:** each prompt includes only the first 1,000 characters of every retrieved file, so functions near the end of a long file (such as `backward` and `relu` in `engine.py`) were probably never seen by the model. Chunking by function instead of by file is the planned fix.

## Known limitations

- **File-level chunks:** each file is one chunk, and only its first part is sent to the model, so long files lose detail.
- **Up to 50 files per repository,** limited to `.py`, `.js`, `.ts`, `.html`, `.css`, `.md`, `.json` and `.txt` files.
- **No line numbers** in citations yet, and the sources list shows all 5 retrieved files even if only one was used.
- **The AI code review is not a security scanner.** It reviews the first 10 files with a general prompt and can report false alarms when a file is cut off.
- **Gemini availability:** models sometimes return a 503 (high demand). The app retries and falls back to other models, but answers can be slow at those times.
- Tested mainly on Python repositories.

## Roadmap

- [ ] Chunk by function and class using Python's `ast` module
- [ ] Citations with file and line numbers
- [ ] Real security scanning (Bandit plus AI explanation, with severity levels)
- [ ] Larger evaluation set (30 questions across several repositories)
- [ ] Hybrid search (keyword plus vector)
- [ ] Docker and deployment

## What I learned

- Building a RAG pipeline end to end: fetching, embedding, retrieval and prompting
- Securing an API with JWT and Google OAuth
- Handling third-party failures: an expired GitHub token (401), model outages (503), and empty files that break embeddings
- Measuring answer quality by hand and tracing wrong answers back to their cause