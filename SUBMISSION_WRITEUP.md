# Banking Customer Support AI Agent using Multi-Agent Architecture

## Project summary

This project demonstrates an AI-assisted banking customer-support workflow. A LangGraph classifier routes unstructured customer messages to focused feedback or query handlers. LangChain connects to an OpenRouter model for classification and personalized responses. SQLite stores support tickets and interaction history, while Streamlit provides a customer-support dashboard.

## Problem statement

Banking support messages can be fragmented across channels, making it difficult to respond empathetically, classify feedback consistently, and provide timely ticket updates. This prototype demonstrates how a routed multi-agent workflow can automate basic support triage while keeping ticket records queryable.

## Objectives

1. Classify incoming messages into positive feedback, negative feedback, or query.
2. Record the inferred sentiment and route each message to an appropriate handler.
3. Respond warmly to positive feedback and empathetically to negative feedback.
4. Create unique six-digit unresolved tickets for negative feedback.
5. Look up and report ticket status from SQLite.
6. Provide dashboard views for ticket management, evaluation, interaction history, and traces.

## Architecture and workflow

`Customer message → Classifier Agent → Positive Feedback Handler | Negative Feedback Handler | Query Handler`

- **Classifier Agent:** detects intent and sentiment. Explicit ticket status requests take the query path.
- **Positive Feedback Handler:** returns a short, warm thank-you response and can personalize it using the customer name.
- **Negative Feedback Handler:** inserts an unresolved ticket in `support_tickets` and then returns the generated ticket number.
- **Query Handler:** extracts a six-digit ticket ID, looks it up in SQLite, and returns its current status or a not-found message.
- **Interaction logging:** stores the message, classification, sentiment, agent path, response, ticket ID, trace, and success status. Optional helpfulness feedback is saved for review and does not train the model.

## Technology stack

- Python
- LangGraph for workflow orchestration
- LangChain with OpenRouter-compatible chat models
- Streamlit for the interactive dashboard
- SQLite for support tickets and interaction logs

## Evaluation

The dashboard includes QA scenarios covering positive feedback, negative feedback, and queries. It reports scenario routing success rate and category coverage. Response personalization, empathy, and status clarity are represented by simple heuristic checks; they are not substitutes for human evaluation. Classifier evaluation does not create tickets.

## Run instructions

Install dependencies using `python -m pip install -r requirements.txt`. Add an OpenRouter key to a local `.env` file using `OPEN_ROUTER_API_KEY`; do not upload or share this file. Run `streamlit run streamlit_app.py` and open `http://localhost:8501`. The app can use local rule-based fallbacks if the model is unavailable.

## Limitations and responsible use

This is an educational prototype, not a production banking system. It does not authenticate customers, connect to core banking systems, or verify identity before returning ticket information. Do not enter real account credentials, payment card details, or sensitive customer data. Review provider data policies before sending any real information to a hosted model.

## Files submitted

- Modular Python source: `app/` and `streamlit_app.py`
- Source walkthrough notebook: `Banking_Customer_Support_AI_Agent.ipynb`
- Dashboard screenshots: `Image/`
- Setup and usage: `README.md`
