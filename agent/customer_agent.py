import streamlit as st
from crewai import Agent, Crew, Process, Task, LLM

from agent.prompts import AGENT_ROLE, AGENT_GOAL, AGENT_BACKSTORY
from tools.knowledge_tool import company_knowledge_tool
from tools.order_tool import order_lookup_tool
from tools.escalation_tool import human_escalation_tool

def get_llm():
    api_key = st.secrets.get("GROQ_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it in Streamlit Cloud > App > Settings > Secrets."
        )

    return LLM(
        model="openai/gpt-oss-20b",
        custom_openai=True,
        base_url="https://api.groq.com/openai/v1",
        api_key=api_key,
        temperature=0.2
    )

def run_support_agent(
    customer_message: str,
    conversation_history: str,
    session_id: str
) -> str:
    agent = Agent(
        role=AGENT_ROLE,
        goal=AGENT_GOAL,
        backstory=AGENT_BACKSTORY,
        tools=[
            company_knowledge_tool,
            order_lookup_tool,
            human_escalation_tool
        ],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
        max_iter=6,
        max_retry_limit=2
    )

    task = Task(
        description=f"""
You are responding to the latest customer message.

CURRENT SESSION ID (use this exact value if creating an escalation ticket):
{session_id}

RECENT CONVERSATION:
{conversation_history}

LATEST CUSTOMER MESSAGE:
{customer_message}

Instructions:
- Use the relevant tools; do not claim to have checked data unless you used the tool.
- For order-specific details, ensure the customer has supplied order ID and
  registered email or phone. If missing, ask for it without calling the lookup tool.
- If the customer asks for a human, call Escalate to Human Support immediately.
- If escalation is required by policy or you cannot resolve the issue, create a ticket.
- After successful escalation, include the returned ticket ID and Pending status.
- If a tool fails, be transparent and do not claim success.
- Answer the customer directly, without showing internal tool output or reasoning.
""",
        expected_output=(
            "A concise, accurate customer-facing response. If escalated, include "
            "the confirmed ticket ID and Pending status."
        ),
        agent=agent
    )

    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=True
    )
    result = crew.kickoff()
    return str(result)
