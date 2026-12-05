from datetime import datetime, timezone
from threading import Lock
from typing import Type
from uuid import uuid4

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

# In-process ticket store. Tickets are scoped by Streamlit session ID.
# This survives Streamlit reruns in the same server process, but not restarts.
_TICKETS = {}
_LOCK = Lock()

def create_ticket(
    session_id: str,
    customer_issue: str,
    summary: str,
    reason: str,
    order_id: str = "Not provided",
    requested_resolution: str = "Human support review requested"
) -> dict:
    ticket = {
        "ticket_id": f"TKT-{uuid4().hex[:8].upper()}",
        "customer_issue": customer_issue,
        "summary": summary,
        "reason": reason,
        "order_id": order_id or "Not provided",
        "requested_resolution": requested_resolution,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "Pending"
    }
    with _LOCK:
        _TICKETS.setdefault(session_id, []).append(ticket)
    return ticket

def get_tickets(session_id: str):
    with _LOCK:
        return list(_TICKETS.get(session_id, []))

class EscalationInput(BaseModel):
    session_id: str = Field(..., description="Current conversation session identifier.")
    customer_issue: str = Field(..., description="Customer's issue in their own words.")
    summary: str = Field(..., description="Concise handoff summary for human support.")
    reason: str = Field(..., description="Why human intervention is required.")
    order_id: str = Field("Not provided", description="Related order ID, if any.")
    requested_resolution: str = Field(
        "Human support review requested",
        description="Resolution or next action requested by customer."
    )

class HumanEscalationTool(BaseTool):
    name: str = "Escalate to Human Support"
    description: str = (
        "Create a Pending support ticket when the customer requests a human, "
        "a policy requires escalation, or the issue cannot safely be resolved. "
        "Include a concise summary, reason, order ID if known, and requested resolution. "
        "The tool confirms creation by returning a ticket ID."
    )
    args_schema: Type[BaseModel] = EscalationInput

    def _run(
        self,
        session_id: str,
        customer_issue: str,
        summary: str,
        reason: str,
        order_id: str = "Not provided",
        requested_resolution: str = "Human support review requested"
    ) -> str:
        ticket = create_ticket(
            session_id, customer_issue, summary, reason,
            order_id, requested_resolution
        )
        return (
            f"TICKET_CREATED: {ticket['ticket_id']}\n"
            f"Status: {ticket['status']}\n"
            "The issue is now in the Pending queue."
        )

human_escalation_tool = HumanEscalationTool()
