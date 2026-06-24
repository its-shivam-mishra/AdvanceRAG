from langgraph.graph import StateGraph, START, END
from application.graph.state import AgentState
from application.graph.nodes import (
    classify_intent, execute_rag, execute_sql,
    devops_slot_filling, devops_approval_gate, devops_commit,
    compose_response
)

def create_workflow(checkpointer=None):
    """
    Creates and compiles the StateGraph for the orchestration engine.
    """
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("classifier", classify_intent)
    workflow.add_node("rag", execute_rag)
    workflow.add_node("sql", execute_sql)
    workflow.add_node("devops_slot_filling", devops_slot_filling)
    workflow.add_node("devops_approval_gate", devops_approval_gate)
    workflow.add_node("devops_commit", devops_commit)
    workflow.add_node("compose", compose_response)
    
    # Define conditional routing from classifier
    def route_intent(state: AgentState):
        intent = state.get("intent", "direct")
        if intent == "rag":
            return "rag"
        elif intent == "sql":
            return "sql"
        elif intent == "devops":
            return "devops_slot_filling"
        else:
            return END  # direct response skips execution and composition
            
    workflow.add_edge(START, "classifier")
    
    workflow.add_conditional_edges(
        "classifier",
        route_intent,
        {
            "rag": "rag",
            "sql": "sql",
            "devops_slot_filling": "devops_slot_filling",
            END: END
        }
    )
    
    def route_devops(state: AgentState):
        messages = state.get("messages", [])
        if messages:
            content = messages[-1].content.lower()
            if "yes" in content or "approve" in content:
                return "devops_commit"
                
        title = state.get("devops_title")
        desc = state.get("devops_description")
        ticket_type = state.get("devops_ticket_type")
        if not title or not desc or not ticket_type:
            return END
            
        return "devops_approval_gate"
        
    workflow.add_conditional_edges(
        "devops_slot_filling",
        route_devops,
        {
            "devops_approval_gate": "devops_approval_gate",
            "devops_commit": "devops_commit",
            END: END
        }
    )
    
    workflow.add_edge("devops_approval_gate", END)
    
    # execution nodes all go to response composition
    workflow.add_edge("rag", "compose")
    workflow.add_edge("sql", "compose")
    workflow.add_edge("devops_commit", "compose")
    workflow.add_edge("compose", END)
    
    app = workflow.compile(checkpointer=checkpointer)
    return app
