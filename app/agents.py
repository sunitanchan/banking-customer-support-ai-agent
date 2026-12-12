"""LangGraph workflow and specialized customer-support agents."""

import os
import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.config import model_name, openrouter_api_key
from app.database import create_ticket, get_ticket, log_interaction

Category = Literal["positive_feedback", "negative_feedback", "query"]


class SupportState(TypedDict, total=False):
    message: str
    customer_name: str
    category: Category
    sentiment: Literal["positive", "negative", "neutral"]
    ticket_number: str
    response: str
    error: str


def _get_llm():
    """Build a LangChain chat model backed by OpenRouter, if configured."""
    key = openrouter_api_key()
    if not key:
        return None
    try:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=model_name(),
            api_key=key,
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            default_headers={
                "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost:8501"),
                "X-Title": os.getenv("OPENROUTER_APP_NAME", "Banking Customer Support AI Agent"),
            },
            temperature=0,
            timeout=20,
            max_retries=1,
        )
    except Exception:
        return None


def classify_message(state: SupportState) -> dict:
    """Classify intent/sentiment; ticket-status intent takes precedence."""
    message = state["message"].strip()
    if re.search(r"\b(ticket|case)\s*#?\s*\d{6}\b", message, re.I) and re.search(
        r"\b(status|update|progress|check|track|where)\b", message, re.I
    ):
        return {"category": "query", "sentiment": "neutral", "classifier_trace": "Ticket status intent matched deterministic rule."}

    llm = _get_llm()
    if llm:
        try:
            result = llm.invoke(
                "Classify this banking support message. Return exactly one category "
                "(positive_feedback, negative_feedback, query), then a pipe, then "
                "one sentiment (positive, negative, neutral). Feedback is an opinion "
                "about service; a query asks for help or information.\nMessage: " + message
            )
            match = re.search(
                r"\b(positive_feedback|negative_feedback|query)\b\s*[|,/;-]+\s*"
                r"\b(positive|negative|neutral)\b",
                str(result.content).strip().lower(),
            )
            if match:
                category, sentiment = match.groups()
                # A complaint can be phrased as a request for help (for example,
                # "my replacement card hasn't arrived"). Route negative sentiment
                # to ticket creation unless it explicitly asks about an existing ticket.
                if sentiment == "negative" and category == "query":
                    category = "negative_feedback"
                return {"category": category, "sentiment": sentiment, "classifier_trace": "OpenRouter classification prompt returned: " + str(result.content).strip()}
        except Exception:
            pass

    lowered = message.lower()
    positive = ("thank", "thanks", "great", "excellent", "appreciate", "helpful",
                "delighted", "wonderful", "resolved", "happy")
    negative = ("not arrived", "hasn't", "hasn’t", "still waiting", "broken",
                "issue", "problem", "inconvenience", "unhappy", "complaint", "poor",
                "late", "failed", "missing", "frustrated", "unable")
    if any(word in lowered for word in positive):
        return {"category": "positive_feedback", "sentiment": "positive", "classifier_trace": "Rule-based positive-feedback keywords matched."}
    if any(word in lowered for word in negative):
        return {"category": "negative_feedback", "sentiment": "negative", "classifier_trace": "Rule-based negative-feedback keywords matched."}
    return {"category": "query", "sentiment": "neutral", "classifier_trace": "No feedback keywords matched; defaulted to query."}


def positive_feedback_handler(state: SupportState) -> dict:
    """Return a warm, name-aware acknowledgment for positive feedback."""
    name = state.get("customer_name", "").strip()
    llm = _get_llm()
    if llm:
        try:
            result = llm.invoke(
                "Write one brief, warm thank-you reply to positive banking support "
                "feedback. Address the customer by name if provided, and preserve "
                "the meaning: we are delighted to assist. Do not invent details.\n"
                f"Customer name: {name or 'not provided'}\nFeedback: {state['message']}"
            )
            response = str(result.content).strip()
            if response:
                return {"response": response}
        except Exception:
            pass
    greeting = f" {name}" if name else ""
    return {"response": f"Thank you for your kind words,{greeting}! We’re delighted to assist you."}


def negative_feedback_handler(state: SupportState) -> dict:
    """Create a durable unresolved ticket before confirming it to the customer."""
    try:
        number = create_ticket(state.get("customer_name", "Customer"), state["message"])
        return {
            "ticket_number": number,
            "response": f"We apologize for the inconvenience. A new ticket #{number} has been created. Our support team will look into this promptly.",
        }
    except Exception as exc:
        return {
            "error": str(exc),
            "response": "We’re sorry for the inconvenience. We couldn’t create a support ticket just now. Please try again shortly.",
        }


def query_handler(state: SupportState) -> dict:
    """Extract a six-digit ticket ID and return its persisted status."""
    match = re.search(r"\b(?:ticket|case)\s*#?\s*(\d{6})\b", state["message"], re.I)
    if not match:
        return {"response": "Please share your six-digit ticket number and I’ll check its status."}
    number = match.group(1)
    ticket = get_ticket(number)
    if not ticket:
        return {"ticket_number": number, "response": f"I couldn’t find ticket #{number}. Please check the number and try again."}
    return {"ticket_number": number, "response": f"Your ticket #{number} is currently marked as: {ticket['status']}."}


def route_message(state: SupportState) -> str:
    return state["category"]


def build_support_graph():
    graph = StateGraph(SupportState)
    graph.add_node("classifier", classify_message)
    graph.add_node("positive_feedback", positive_feedback_handler)
    graph.add_node("negative_feedback", negative_feedback_handler)
    graph.add_node("query", query_handler)
    graph.add_edge(START, "classifier")
    graph.add_conditional_edges(
        "classifier",
        route_message,
        {"positive_feedback": "positive_feedback", "negative_feedback": "negative_feedback", "query": "query"},
    )
    for node in ("positive_feedback", "negative_feedback", "query"):
        graph.add_edge(node, END)
    return graph.compile()


support_graph = build_support_graph()


def handle_message(message: str, customer_name: str = "") -> SupportState:
    if not message.strip():
        raise ValueError("Enter a message before sending.")
    result = support_graph.invoke({"message": message.strip(), "customer_name": customer_name.strip()})
    route_name = {
        "positive_feedback": "Positive Feedback Handler",
        "negative_feedback": "Negative Feedback Handler",
        "query": "Query Handler",
    }[result["category"]]
    result["agent_path"] = f"Classifier → {route_name}"
    result["interaction_id"] = log_interaction(
        customer_name=customer_name.strip() or "Customer",
        message=message.strip(),
        category=result["category"],
        sentiment=result.get("sentiment", "neutral"),
        response=result.get("response", ""),
        ticket_number=result.get("ticket_number"),
        agent_path=result["agent_path"],
        prompt_trace=result.get("classifier_trace", "No classifier trace recorded."),
        success=not bool(result.get("error")),
    )
    return result
