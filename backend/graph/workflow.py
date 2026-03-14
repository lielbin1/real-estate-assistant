# LangGraph Workflow
#
# Main workflow connecting all agents and nodes

import logging
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from config.llm import get_llm
from agents.router_agent import create_router_agent
from agents.extraction_agent import create_extraction_agent
from agents.clarification_agent import create_clarification_agent
from agents.response_agent import create_response_agent
from graph.nodes.validation_node import validate_node
from graph.nodes.calculation_node import calculate_node

logger = logging.getLogger(__name__)


# Define the state
class GraphState(TypedDict):
    """State passed between nodes in the graph"""
    user_message: str
    routing_decision: Optional[dict]
    extracted_data: Optional[dict]
    validation_result: Optional[dict]
    calculation_result: Optional[dict]
    final_response: Optional[str]


# Initialize agents
llm = get_llm()
router_agent = create_router_agent(llm)
extraction_agent = create_extraction_agent(llm)
clarification_agent = create_clarification_agent(llm)
response_agent = create_response_agent(llm)


# Node functions
def router_node(state: GraphState) -> GraphState:
    """Router node - determines intent"""
    logger.info("=== ROUTER NODE ===")

    user_message = state['user_message']
    decision = router_agent.route(user_message)

    state['routing_decision'] = decision.dict()
    return state


def extraction_node(state: GraphState) -> GraphState:
    """Extraction node - extracts structured data"""
    logger.info("=== EXTRACTION NODE ===")

    user_message = state['user_message']
    routing_context = state.get('routing_decision', {})

    extracted = extraction_agent.extract(user_message, routing_context)

    state['extracted_data'] = extracted.dict()
    return state


def validation_node_wrapper(state: GraphState) -> GraphState:
    """Validation node - validates extracted data"""
    logger.info("=== VALIDATION NODE ===")

    extracted_data = state.get('extracted_data', {})

    validation_result = validate_node(extracted_data)

    state['validation_result'] = validation_result.dict()
    return state


def clarification_node(state: GraphState) -> GraphState:
    """Clarification node - asks for missing info"""
    logger.info("=== CLARIFICATION NODE ===")

    user_message = state["user_message"]
    routing_decision = state.get("routing_decision", {})

    # Build richer clarification context from available state
    clarification_context = {
        "intent": routing_decision.get("category"),
        "reasoning": routing_decision.get("reasoning", ""),
        "confidence": routing_decision.get("confidence", ""),
        "missing_fields": state.get("missing_fields", []),
        "ambiguous_fields": state.get("ambiguous_fields", []),
        "candidate_values": state.get("candidate_values", {}),
        "extracted_entities": state.get("extracted_entities", {}),
    }

    clarification = clarification_agent.clarify(
        user_message=user_message,
        routing_context=clarification_context
    )

    state["clarification_response"] = clarification.model_dump()
    state["final_response"] = clarification.clarification_question
    return state


def calculation_node_wrapper(state: GraphState) -> GraphState:
    """Calculation node - executes query"""
    logger.info("=== CALCULATION NODE ===")

    extracted_data = state.get('extracted_data', {})
    validation_result = state.get('validation_result', {})

    calculation_result = calculate_node(extracted_data, validation_result)

    state['calculation_result'] = calculation_result.dict()
    return state


def response_node(state: GraphState) -> GraphState:
    """Response node - formats final answer"""
    logger.info("=== RESPONSE NODE ===")

    user_message = state['user_message']
    calculation_result = state.get('calculation_result', {})

    response = response_agent.generate_response(
        user_message,
        calculation_result=calculation_result
    )

    state['final_response'] = response
    return state


def error_response_node(state: GraphState) -> GraphState:
    """Error response node - handles errors"""
    logger.info("=== ERROR RESPONSE NODE ===")

    user_message = state['user_message']
    validation_result = state.get('validation_result', {})

    errors = validation_result.get('errors', ['Unknown error'])
    error_message = ' '.join(errors)

    response = response_agent.generate_response(
        user_message,
        error_message=error_message
    )

    state['final_response'] = response
    return state


# Conditional edges
def should_extract(state: GraphState) -> str:
    """Decide if we should extract data or clarify"""
    decision = state.get('routing_decision', {})
    next_agent = decision.get('next_agent', 'extraction_agent')

    if next_agent == 'clarification_agent':
        return 'clarify'
    elif next_agent == 'error_handler':
        return 'error'
    else:
        return 'extract'


def should_calculate(state: GraphState) -> str:
    """Decide if we should calculate or handle error/clarification"""
    validation = state.get('validation_result', {})
    action = validation.get('action', 'continue')

    if action == 'continue':
        return 'calculate'
    elif action == 'clarify':
        return 'clarify'
    else:
        return 'error'


# Build the graph
def build_graph():
    """Build and compile the LangGraph workflow"""

    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("router", router_node)
    workflow.add_node("extraction", extraction_node)
    workflow.add_node("validation", validation_node_wrapper)
    workflow.add_node("clarification", clarification_node)
    workflow.add_node("calculation", calculation_node_wrapper)
    workflow.add_node("response", response_node)
    workflow.add_node("error_response", error_response_node)

    # Set entry point
    workflow.set_entry_point("router")

    # Add edges
    workflow.add_conditional_edges(
        "router",
        should_extract,
        {
            "extract": "extraction",
            "clarify": "clarification",
            "error": "error_response"
        }
    )

    workflow.add_edge("extraction", "validation")

    workflow.add_conditional_edges(
        "validation",
        should_calculate,
        {
            "calculate": "calculation",
            "clarify": "clarification",
            "error": "error_response"
        }
    )

    workflow.add_edge("calculation", "response")

    # All end at END
    workflow.add_edge("response", END)
    workflow.add_edge("clarification", END)
    workflow.add_edge("error_response", END)

    # Compile
    graph = workflow.compile()

    return graph


# Create the graph
graph = build_graph()


# Helper function to invoke the graph
def process_query(user_message: str) -> str:
    """
    Process a user query through the complete workflow.

    Args:
        user_message: User's query

    Returns:
        Final response string
    """
    logger.info("="*80)
    logger.info(f"PROCESSING QUERY: {user_message}")
    logger.info("="*80)

    # Initialize state
    initial_state = {
        'user_message': user_message
    }

    # Run the graph
    final_state = graph.invoke(initial_state)

    # Extract final response
    response = final_state.get('final_response', 'No response generated')

    logger.info("="*80)
    logger.info("QUERY PROCESSING COMPLETE")
    logger.info("="*80)

    return response
  
