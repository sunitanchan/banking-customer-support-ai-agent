"""Streamlit dashboard for the banking customer-support agent."""

import streamlit as st

from app.agents import handle_message
from app.config import model_name, openrouter_api_key
from app.database import (initialize_database, list_interactions, list_tickets,
                          record_user_feedback, update_ticket_status)
from app.evaluation import evaluate_classifier, score_reply_quality

st.set_page_config(page_title="Banking Support AI", page_icon="🏦", layout="wide")
initialize_database()

st.markdown("""
<style>
  .block-container {max-width: 1280px; padding-top: 2rem;}
  [data-testid="stMetric"] {background:#f4f7fb; border:1px solid #e6ebf2;
    padding:16px 18px; border-radius:14px;}
  .hero {padding:24px 28px; border-radius:18px; margin-bottom:18px;
    background:linear-gradient(120deg,#102a43,#15616d); color:white;}
  .hero p {color:#d9e8ed; margin-bottom:0;}
</style>
""", unsafe_allow_html=True)

tickets = list_tickets()
total = len(tickets)
unresolved = sum(t["status"] == "Unresolved" for t in tickets)
in_progress = sum(t["status"] == "In Progress" for t in tickets)
resolved = sum(t["status"] == "Resolved" for t in tickets)

st.markdown(
    "<div class='hero'><h1>Banking Customer Support</h1>"
    "<p>AI-assisted service, feedback routing, and ticket tracking in one workspace.</p></div>",
    unsafe_allow_html=True,
)

metric_cols = st.columns(4)
for col, label, value in zip(
    metric_cols,
    ("Total tickets", "Unresolved", "In progress", "Resolved"),
    (total, unresolved, in_progress, resolved),
):
    col.metric(label, value)

with st.sidebar:
    st.title("Support workspace")
    st.caption("LangGraph · LangChain · SQLite")
    if openrouter_api_key():
        st.success(f"OpenRouter · {model_name()}")
    else:
        st.warning("OpenRouter key not detected; local fallback is active.")
    st.caption("The API key is read from .env and never displayed.")

chat_tab, evaluation_tab, logs_tab, tickets_tab = st.tabs([
    "💬 Customer conversation", "🧪 Model evaluation", "🔎 Logs & traces", "🎫 Ticket operations"
])

with chat_tab:
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        st.subheader("Customer message")
        if "messages" not in st.session_state:
            st.session_state.messages = []
        for item in st.session_state.messages:
            with st.chat_message(item["role"]):
                st.markdown(item["content"])
                if item.get("category"):
                    st.caption(f"Classification: {item['category'].replace('_', ' ').title()} · Sentiment: {item.get('sentiment', 'neutral').title()}")
                    st.caption(f"Agent Path: {item.get('agent_path', '')}")
                    if item.get("ticket_number"):
                        st.caption(f"Database action: ticket #{item['ticket_number']} · {item.get('ticket_action', 'lookup or create')}")

        with st.form("support_form", clear_on_submit=True):
            customer_name = st.text_input("Customer name", placeholder="e.g. Maya")
            message = st.text_area(
                "Message", placeholder="Tell us how we can help…", height=120
            )
            submitted = st.form_submit_button("Process message", type="primary")
        if submitted:
            if not message.strip():
                st.warning("Please enter a message.")
            else:
                st.session_state.messages.append({"role": "user", "content": message.strip()})
                with st.spinner("Classifying and routing your message…"):
                    result = handle_message(message, customer_name)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["response"],
                    "category": result["category"],
                    "sentiment": result.get("sentiment", "neutral"),
                    "agent_path": result["agent_path"],
                    "ticket_number": result.get("ticket_number"),
                    "ticket_action": "created" if result["category"] == "negative_feedback" else "status checked",
                    "sentiment": result.get("sentiment", "neutral"),
                    "interaction_id": result["interaction_id"],
                })
                st.rerun()

    with right:
        st.subheader("How the agents work")
        st.markdown(
            """1. **Classifier agent** identifies feedback/query intent and sentiment.
2. **Feedback handler** thanks positive feedback or logs negative feedback as a ticket.
3. **Query handler** extracts a six-digit ticket number and reads its SQLite status."""
        )
        st.info("Try: ‘Thanks for resolving my card issue’, ‘My replacement card has not arrived’, or ‘Check ticket #650932’.")
        st.caption("Negative feedback creates a real unresolved ticket in the local database.")

with evaluation_tab:
    st.subheader("Model and routing QA")
    st.caption("Classification scenarios use the configured classifier. The QA run does not create tickets or alter support records.")
    if st.button("Run evaluation scenarios", type="primary"):
        st.session_state.evaluation = evaluate_classifier()
        st.session_state.reply_scores = score_reply_quality()
    report = st.session_state.get("evaluation")
    if report:
        e1, e2, e3 = st.columns(3)
        e1.metric("Routing success", f"{report['routing_success_rate']:.0%}", f"{report['passed']}/{report['total']} scenarios")
        e2.metric("Category coverage", f"{report['coverage']}/{report['categories']}")
        scores = st.session_state.reply_scores
        e3.metric("Response QA", f"{sum(scores[k] for k in ('personalization','empathy','clarity'))}/3", "sample-based heuristic")
        st.dataframe([
            {"Scenario": row["id"], "Expected": row["expected"], "Actual": row["actual"],
             "Sentiment": row["sentiment"], "Routing": "PASS" if row["passed"] else "FAIL"}
            for row in report["results"]
        ], use_container_width=True, hide_index=True)
        with st.expander("Response quality samples"):
            st.write("Personalized positive reply:", scores["positive_sample"])
            st.write("Ticket status clarity:", scores["query_sample"])
            st.caption("Empathy, personalization, and clarity are transparent heuristic checks; review responses before treating them as production quality scores.")
    else:
        st.info("Run the scenario suite to see routing accuracy, category coverage, and response QA samples.")

with logs_tab:
    st.subheader("Interaction history and agent traces")
    interactions = list_interactions()
    if not interactions:
        st.info("Interactions will appear here after messages are processed.")
    else:
        successes = sum(row["success"] for row in interactions)
        l1, l2, l3 = st.columns(3)
        l1.metric("Logged interactions", len(interactions))
        l2.metric("Agent success rate", f"{successes / len(interactions):.0%}")
        rated = [row["user_feedback"] for row in interactions if row["user_feedback"] is not None]
        l3.metric("Helpful feedback", f"{sum(rated)}/{len(rated)}" if rated else "Not rated")
        selected_id = st.selectbox("Inspect interaction", [row["interaction_id"] for row in interactions])
        selected = next(row for row in interactions if row["interaction_id"] == selected_id)
        st.markdown(f"**Message:** {selected['message']}")
        st.markdown(f"**Classification:** {selected['category']} · **Sentiment:** {selected['sentiment']}")
        st.markdown(f"**Agent Path:** {selected['agent_path']}")
        st.markdown(f"**Response:** {selected['response']}")
        st.markdown(f"**Ticket action / ID:** {'created or queried' if selected['ticket_number'] else 'none'} · {selected['ticket_number'] or '—'}")
        with st.expander("Prompt and classifier trace"):
            st.code(selected["prompt_trace"] or "No trace available.")
        feedback_col, _ = st.columns([1, 3])
        with feedback_col:
            with st.form("interaction_feedback"):
                helpful = st.radio("Was this response helpful?", ["👍 Yes", "👎 No"], horizontal=True, key=f"helpful_{selected_id}")
                rate = st.form_submit_button("Save feedback")
            if rate:
                record_user_feedback(selected_id, helpful == "👍 Yes")
                st.success("Thanks — feedback saved for future review.")
                st.rerun()
        st.markdown("**Recent history**")
        st.dataframe([
            {"Time": row["created_at"], "Message": row["message"], "Agent": row["agent_path"],
             "Ticket": row["ticket_number"] or "—", "Success": "Yes" if row["success"] else "No"}
            for row in interactions
        ], use_container_width=True, hide_index=True)

with tickets_tab:
    st.subheader("Ticket operations")
    if not tickets:
        st.info("No tickets yet. Submit negative feedback in Customer conversation to create one.")
    else:
        st.dataframe(
            [{"Ticket #": t["ticket_number"], "Customer": t["customer_name"],
              "Issue": t["message"], "Status": t["status"], "Created": t["created_at"]}
             for t in tickets],
            use_container_width=True,
            hide_index=True,
        )
        with st.form("ticket_update_form"):
            ticket_ids = [t["ticket_number"] for t in tickets]
            selected_ticket = st.selectbox("Ticket", ticket_ids)
            new_status = st.selectbox("Update status", ["Unresolved", "In Progress", "Resolved"])
            update = st.form_submit_button("Save status")
        if update:
            if update_ticket_status(selected_ticket, new_status):
                st.success(f"Ticket #{selected_ticket} updated to {new_status}.")
                st.rerun()
            st.error("Ticket not found.")
