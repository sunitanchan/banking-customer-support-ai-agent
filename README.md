# Banking Customer Support AI Agent

A modular banking-support demo using **LangGraph** for agent routing, **LangChain + OpenRouter** for model calls, **SQLite** for ticket and interaction persistence, and **Streamlit** for the dashboard.

## Features

- Classifies messages as positive feedback, negative feedback, or a query and records sentiment.
- Generates a personalized acknowledgment for positive feedback.
- Creates a unique six-digit unresolved ticket for negative feedback.
- Looks up ticket status from SQLite.
- Provides ticket metrics, status management, evaluation scenarios, interaction history, traces, and optional user helpfulness feedback.
- Falls back to local rules and response templates when OpenRouter is unavailable.

## Dashboard preview

Screenshots are in [`Image/`](Image/):

![Customer support dashboard](Image/Front%20end%20UI.JPG)

Additional screenshots: [Ticket Operations](Image/Ticket%20Operations.JPG), [Model Evaluation](Image/Model%20evaluation.JPG), and [Logs and Traces](Image/Logs%20and%20traces.JPG).

## Project layout

```text
app/
  agents.py       # Classifier, feedback/query handlers, LangGraph routing
  config.py       # Environment and database-path configuration
  database.py     # SQLite schema and ticket/log operations
  evaluation.py   # QA scenarios and heuristic response checks
data/             # Local SQLite database (ignored by Git)
Image/            # Dashboard screenshots
streamlit_app.py  # Streamlit user interface
Banking_Customer_Support_AI_Agent.ipynb  # Submission/source walkthrough
SUBMISSION_WRITEUP.md  # Project write-up source
run_app.bat       # Windows launcher
requirements.txt
.env.example
```

## Setup

Requires Python 3.10 or newer. In PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Configure `.env` with `OPEN_ROUTER_API_KEY` (also accepts `OPENROUTER_API_KEY`). Select a model available to your OpenRouter account with `OPENROUTER_MODEL`; the default is `openai/gpt-4o-mini`. See [`.env.example`](.env.example) for the variable names. Never commit `.env` or share its contents.

## Run

Windows: double-click `run_app.bat`, or run:

```powershell
streamlit run streamlit_app.py
```

Open [http://localhost:8501](http://localhost:8501) while the local server is running. SQLite initializes automatically at `data/support_tickets.db`. Set `DATABASE_PATH` to override the location.

## Evaluation and observability

The **Model evaluation** tab runs a fixed classification QA set and reports routing accuracy and category coverage. Sample response checks for personalization, empathy, and status clarity are heuristic indicators, not human quality ratings. Evaluation scenarios do not create tickets.

The **Logs & traces** tab displays saved interactions, classifier output, agent path, responses, ticket IDs/actions, and success rate. Users can optionally rate helpfulness. Feedback is retained for review and does not automatically train or alter the model.

For an educational walkthrough and submission summary, see [`Banking_Customer_Support_AI_Agent.ipynb`](Banking_Customer_Support_AI_Agent.ipynb) and [`SUBMISSION_WRITEUP.md`](SUBMISSION_WRITEUP.md).

## Agent flow

```text
START -> classifier -> positive feedback handler -> END
                    -> negative feedback handler -> END
                    -> query handler -> END
```

Ticket IDs are stored as six-character strings so leading zeroes are preserved. SQL values are parameterized. Supported statuses are `Unresolved`, `In Progress`, and `Resolved`.

## Security and data

- `.env`, local databases, logs, caches, and build artifacts are excluded by [`.gitignore`](.gitignore).
- Customer messages and interaction records are stored locally in SQLite; do not put real banking credentials, account numbers, or other sensitive personal data into this demo.
- OpenRouter receives the user message when model-backed classification or response generation is used. Review applicable service and data policies before using real customer data.
