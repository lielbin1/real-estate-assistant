# Router Agent
#
# Determines:
# - What is the purpose
# - Is the request supported
# - Is clarification needed

import logging
from langchain_core.messages import SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import Literal
from core.prompt_loader import load_prompt

# Configure logger
logger = logging.getLogger(__name__)


class RoutingDecision(BaseModel):
    """Routing decision structure"""

    category: Literal[
        "portfolio_pnl",
        "property_pnl",
        "property_comparison",
        "financial_breakdown",
        "tenant_analysis",
        "clarification_needed",
        "unsupported"
    ] = Field(description="The category of the user request")

    reasoning: str = Field(description="Brief explanation for the routing decision")

    confidence: Literal["high", "medium", "low"] = Field(
        description="Confidence level in the routing decision"
    )

    next_agent: Literal[
        "extraction_agent",
        "clarification_agent",
        "error_handler"
    ] = Field(description="Which agent should handle this request next")


class RouterAgent:
    """
    Router Agent - Entry point for all user queries.

    Responsibilities:
    1. Classify the type of request
    2. Determine if the request is supported
    3. Decide if clarification is needed
    4. Route to the appropriate next agent
    """

    def __init__(self, llm):
        self.llm = llm
        self.parser = JsonOutputParser(pydantic_object=RoutingDecision)
        self.system_prompt = load_prompt("router_prompt")

    def route(self, user_message: str) -> RoutingDecision:
        """
        Route a user message to the appropriate agent.

        Args:
            user_message: The user's query

        Returns:
            RoutingDecision object with routing information
        """

        logger.info(f"Router Agent received message: {user_message}")

        messages = [
            SystemMessage(content=self.system_prompt),
            SystemMessage(content=f"User query: {user_message}"),
            SystemMessage(content=f"Respond with JSON matching this format:\n{self.parser.get_format_instructions()}")
        ]

        # Get LLM response
        response = self.llm.invoke(messages)

        # Parse the response
        parsed_response = self.parser.parse(response.content)

        # Convert to RoutingDecision model
        decision = RoutingDecision(**parsed_response)

        # Log the routing decision
        self.log_routing_decision(user_message, decision)

        return decision

    def log_routing_decision(self, user_message: str, decision: RoutingDecision):
        """Log routing decision for debugging and monitoring"""
        logger.info("="*70)
        logger.info("ROUTER AGENT - ROUTING DECISION")
        logger.info("="*70)
        logger.info(f"User Message: {user_message}")
        logger.info(f"Category: {decision.category}")
        logger.info(f"Reasoning: {decision.reasoning}")
        logger.info(f"Confidence: {decision.confidence}")
        logger.info(f"Next Agent: {decision.next_agent}")
        logger.info("="*70)


# Factory function to create router agent
def create_router_agent(llm):
    """Create and return a RouterAgent instance"""
    return RouterAgent(llm)
