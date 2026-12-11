"""Deterministic QA scenarios for the classifier and response workflow."""

from app.agents import classify_message, positive_feedback_handler, query_handler
from app.database import list_tickets

SCENARIOS = [
    {"id": "positive-thanks", "role": "positive_feedback", "message": "Thanks for resolving my credit card issue.", "name": "Asha", "expected": "positive_feedback"},
    {"id": "negative-card-delivery", "role": "negative_feedback", "message": "My debit card replacement has not arrived.", "name": "Ravi", "expected": "negative_feedback"},
    {"id": "negative-login", "role": "negative_feedback", "message": "I am frustrated because I cannot access net banking.", "name": "Mina", "expected": "negative_feedback"},
    {"id": "query-ticket-status", "role": "query", "message": "Could you check the status of ticket 650932?", "name": "Dev", "expected": "query"},
    {"id": "query-card-limit", "role": "query", "message": "What is my daily debit card limit?", "name": "Noah", "expected": "query"},
    {"id": "positive-service", "role": "positive_feedback", "message": "Your support team was helpful and excellent.", "name": "Sara", "expected": "positive_feedback"},
]


def evaluate_classifier() -> dict:
    """Run classification QA using the current configured classifier."""
    results = []
    for scenario in SCENARIOS:
        output = classify_message({"message": scenario["message"]})
        actual = output.get("category", "unknown")
        results.append({
            **scenario,
            "actual": actual,
            "sentiment": output.get("sentiment", "unknown"),
            "trace": output.get("classifier_trace", ""),
            "passed": actual == scenario["expected"],
        })
    passed = sum(row["passed"] for row in results)
    return {
        "results": results,
        "total": len(results),
        "passed": passed,
        "routing_success_rate": passed / len(results) if results else 0.0,
        "coverage": len({row["expected"] for row in results}),
        "categories": 3,
    }


def score_reply_quality() -> dict:
    """Score response examples on simple QA dimensions; this is heuristic QA."""
    positive = positive_feedback_handler({
        "message": "Thanks for helping me.", "customer_name": "Asha", "sentiment": "positive"
    })["response"]
    tickets = list_tickets(limit=1)
    ticket_number = tickets[0]["ticket_number"] if tickets else "000000"
    query = query_handler({"message": f"Check ticket {ticket_number}"})["response"]
    return {
        "personalization": int("Asha" in positive),
        "empathy": int("Thank you" in positive),
        "clarity": int("currently marked as:" in query),
        "positive_sample": positive,
        "query_sample": query,
    }
