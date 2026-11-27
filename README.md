# Customer Feedback Analyzer

Paste customer reviews into a dashboard and an LLM tags each one with a sentiment label, a 1–5 score and a one-word theme. The dashboard summarizes the batch and can save results to a local SQLite database.

```
Streamlit dashboard (app.py)  ──HTTP POST /analyze──▶  FastAPI backend (api.py)  ──▶  LLM via OmniRoute
        │
        └── saves / loads results ──▶  SQLite (database.py → feedback.db)
```

The dashboard never calls the LLM directly. It calls the project's own backend, which keeps the prompt and API key in one place.

## Project structure

| File | What it does |
|---|---|
| `api.py` | FastAPI backend. `POST /analyze` sends one review to the LLM and returns `label`, `score` and `theme`. |
| `app.py` | Streamlit dashboard. Splits pasted text into reviews, calls the backend for each, shows a results table and summary, and saves to the database. |
| `database.py` | SQLite helpers: `init_db()`, `save_results()`, `load_history()`. |
| `feedback.db` | The SQLite database file, created automatically on first run. |
| `pyproject.toml` / `uv.lock` | Dependencies, managed with [uv](https://docs.astral.sh/uv/). |

## Requirements

- Python 3.15+
- [uv](https://docs.astral.sh/uv/)
- An LLM endpoint that speaks the Gemini API. This project uses a local OmniRoute server at `http://localhost:20128`. To use a different server, change `base_url` in `api.py`.

## Setup

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Create a `.env` file (in this folder or a parent folder) with:

   ```env
   OPENAI_API_KEY=your-omniroute-key
   LLM_MODEL=your-model-name
   ```

   `OPENAI_API_KEY` is the key for your OmniRoute server. Despite the name, it doesn't need to be an OpenAI key. `LLM_MODEL` must be a model name your server offers.

3. Start your OmniRoute server.

## Running

The app needs **two terminals**, both opened in this folder.

**Terminal 1 — backend:**

```bash
uv run fastapi dev api.py
```

The API runs at http://127.0.0.1:8000. Interactive docs are at http://127.0.0.1:8000/docs.

**Terminal 2 — dashboard:**

```bash
uv run streamlit run app.py
```

The dashboard opens at http://localhost:8501.

Run both commands from inside `Project_feedback`, because `feedback.db` is created in the current folder.

## Using the dashboard

1. Paste reviews into the text box, one per line.
2. Click **Analyze**.
3. Read the results table and the summary: number of reviews, average score, % positive, and the most common theme.
4. Click **💾 Save to database** to keep the results.
5. Open **📚 Saved history** to see everything saved so far.

If one review fails, it shows up as `error` and the rest of the batch still runs.

## API

### `POST /analyze`

Request:

```json
{ "text": "The food arrived cold and 40 minutes late." }
```

Response:

```json
{ "label": "negative", "score": 1, "theme": "delivery" }
```

| Field | Type | Values |
|---|---|---|
| `label` | string | `positive`, `negative` or `neutral` |
| `score` | integer | 1 (very bad) to 5 (very good) |
| `theme` | string | one lowercase word, e.g. `delivery`, `taste`, `price`, `service`, `quality` |

If the model's reply can't be parsed into this shape, the endpoint returns **HTTP 502** with the raw reply in `detail`.

Example with curl:

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "Amazing taste, will order again!"}'
```

## How structured output works here

`api.py` defines the expected shape as a Pydantic model (`Analysis`). OmniRoute ignores the Gemini SDK's `response_schema` setting, so the backend does two things itself:

1. It puts `Analysis.model_json_schema()` in the prompt, so the model sees the exact field names and types.
2. It strips any ```` ```json ```` fences from the reply and validates it with `Analysis.model_validate_json()`.

If you connect directly to Google's Gemini API, you can use `response_schema=Analysis` and `response.parsed` instead.

## Database

`feedback.db` has a single table:

```sql
CREATE TABLE feedback (
    id     INTEGER PRIMARY KEY,
    review TEXT,
    label  TEXT,
    score  INTEGER,
    theme  TEXT
);
```

To start fresh, stop the dashboard and delete `feedback.db`. It will be created again on the next run.
