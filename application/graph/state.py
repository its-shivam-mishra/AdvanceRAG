from typing import TypedDict, Annotated, List, Dict, Any
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    """
    Represents the state of our agent orchestration graph.
    """
    messages: Annotated[list[BaseMessage], add_messages]
    intent: str
    context: List[Dict[str, Any]]
    citations: List[str]
    devops_title: str | None
    devops_description: str | None
    devops_ticket_type: str | None
