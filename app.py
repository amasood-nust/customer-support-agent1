import uuid
import streamlit as st

from agent.customer_agent import run_support_agent
from utils.memory import add_message, format_history
from tools.escalation_tool import get_tickets, create_ticket

st.set_page_config(
    page_title="ShopEase Customer Support",
    page_icon="🛍️",
    layout="wide"
)

st.title("🛍️ ShopEase Customer Support")
st.caption("AI-powered customer support demonstration")

# One conversation identity per Streamlit browser session.
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "busy" not in st.session_state:
    st.session_state.busy = False

with st.sidebar:
    st.header("Support dashboard")
    st.metric("Pending tickets", len(get_tickets(st.session_state.session_id)))
    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.divider()
    st.subheader("Pending")
    tickets = get_tickets(st.session_state.session_id)
    if not tickets:
        st.info("No pending tickets in this session.")
    else:
        for ticket in reversed(tickets):
            with st.expander(
                f"{ticket['ticket_id']} · {ticket['status']}",
                expanded=False
            ):
                st.write("**Summary**")
                st.write(ticket["summary"])
                st.write("**Reason**")
                st.write(ticket["reason"])
                st.write("**Order ID**")
                st.write(ticket["order_id"])
                st.write("**Requested resolution**")
                st.write(ticket["requested_resolution"])
                st.caption(ticket["created_at"])

# Render conversation
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("How can we help you today?")

if prompt:
    add_message(st.session_state.messages, "user", prompt)

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        response_area = st.empty()
        try:
            # A direct human request is handled deterministically before the LLM.
            # This guarantees the request is not ignored by model tool selection.
            lower = prompt.casefold()
            human_phrases = [
                "human", "real person", "live agent", "talk to someone",
                "speak to someone", "customer representative",
                "supervisor", "manager", "human agent"
            ]
            direct_human_request = any(p in lower for p in human_phrases)

            if direct_human_request:
                ticket = create_ticket(
                    session_id=st.session_state.session_id,
                    customer_issue=prompt,
                    summary=(
                        "Customer explicitly requested human support. "
                        "Review the conversation and contact the customer "
                        "through the appropriate support channel."
                    ),
                    reason="Explicit customer request for human support",
                    requested_resolution="Human support representative to review the request"
                )
                answer = (
                    f"Of course. I've escalated your request to our human "
                    f"support team. Your ticket ID is **{ticket['ticket_id']}** "
                    f"and its status is **Pending**."
                )
            else:
                history = format_history(st.session_state.messages[:-1])
                with st.spinner("Our support assistant is checking..."):
                    answer = run_support_agent(
                        customer_message=prompt,
                        conversation_history=history,
                        session_id=st.session_state.session_id
                    )

            response_area.markdown(answer)
            add_message(st.session_state.messages, "assistant", answer)

        except Exception as exc:
            answer = (
                "I'm sorry, but our support assistant is temporarily "
                "unavailable. Please try again shortly or request human support."
            )
            response_area.markdown(answer)
            add_message(st.session_state.messages, "assistant", answer)
            # Technical detail is logged for the app operator, not shown as customer data.
            st.error(f"Application error: {type(exc).__name__}: {exc}")

    st.rerun()
