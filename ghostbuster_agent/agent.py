from google.adk.agents.llm_agent import Agent
from .tools.gmail import get_recent_emails

root_agent = Agent(
    model="gemini-3.8-flash",
    name="ghostbuster_agent",
    instruction="Read recent email notifications using your Gmail tool.",
    tools=[get_recent_emails],
)
