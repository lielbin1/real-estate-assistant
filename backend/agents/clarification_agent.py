# Clarification Agent
#
# Handles clarification requests when:
# - The query is in scope, but required information is missing
# - The query is ambiguous
# - Multiple valid interpretations or entity matches are possible
#
# NOTE:
# - This agent ONLY handles in-scope financial real estate queries
# - Off-topic or unsupported queries are handled elsewhere
# - This agent does NOT validate against the DB by itself; it only asks
#   the user for the missing or ambiguous information

import logging
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field
from core.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class ClarificationResponse(BaseModel):
    """Structured response from clarification agent."""

    clarification_type: Literal[
        "missing_property",
        "missing_timeframe",
        "missing_metric",
        "missing_scope",
        "missing_comparison_target",
        "ambiguous_property",
        "ambiguous_timeframe",
        "ambiguous_metric",
        "ambiguous_entity",
        "invalid_property",
        "invalid_tenant",
        "invalid_entities",
    ] = Field(description="Type of clarification needed")

    clarification_question: str = Field(
        description="A short, clear question to ask the user"
    )

    missing_information: List[str] = Field(
        default_factory=list,
        description="Specific missing or ambiguous items"
    )

    suggested_examples: List[str] = Field(
        default_factory=list,
        description="2-3 concrete examples to guide the user"
    )

    follow_up_context: str = Field(
        description="Short context summary to preserve the user's original goal"
    )


class ClarificationAgent:
    """
    Clarification Agent - asks the user for missing or ambiguous information.

    Responsibilities:
    1. Identify what is missing or ambiguous
    2. Ask one clear clarification question
    3. Provide helpful examples
    4. Preserve context for the next user turn

    Assumptions:
    - The router already determined the query is in scope
    - The query cannot yet be answered due to missing/ambiguous information
    """

    def __init__(self, llm):
        self.llm = llm
        self.system_prompt = load_prompt("clarification_prompt")
        self.structured_llm = llm.with_structured_output(ClarificationResponse)

    def clarify(
        self,
        user_message: str,
        routing_context: Optional[Dict[str, Any]] = None
    ) -> ClarificationResponse:
        """
        Generate a clarification question for an ambiguous or incomplete query.

        Args:
            user_message: The original user query
            routing_context: Optional structured context from router / extractor / validator

        Returns:
            ClarificationResponse
        """
        logger.info("Clarification Agent received message: %s", user_message)

        context_info = self._format_context(routing_context)

        prompt = f"""
{self.system_prompt}

{context_info}

User Query:
"{user_message}"

The query is in scope for the financial real estate assistant,
but it cannot yet be answered because some required information is missing
or ambiguous.

Generate a structured clarification response.
"""

        response = self.structured_llm.invoke(prompt)
        self.log_clarification(user_message, response, routing_context)
        return response

    def clarify_validation_failure(
        self,
        user_message: str,
        validation_result: Dict[str, Any]
    ) -> ClarificationResponse:
        """
        Generate a clarification question specifically for validation failures.

        Args:
            user_message: The original user query
            validation_result: Validation result with invalid entities and suggestions

        Returns:
            ClarificationResponse with suggestions for invalid entities
        """
        logger.info("Clarification Agent handling validation failure")

        routing_context = {
            "intent": "validation_failed",
            "reasoning": "Entities mentioned in query were not found in database",
            "validation_result": validation_result
        }

        return self.clarify(user_message, routing_context)

    def _format_context(self, routing_context: Optional[Dict[str, Any]]) -> str:
        """Format structured context for the LLM prompt."""
        if not routing_context:
            return "No additional routing context provided."

        intent = routing_context.get("intent", "unknown")
        reasoning = routing_context.get("reasoning", "")
        missing_fields = routing_context.get("missing_fields", [])
        ambiguous_fields = routing_context.get("ambiguous_fields", [])
        candidate_values = routing_context.get("candidate_values", {})
        extracted_entities = routing_context.get("extracted_entities", {})

        # Handle validation results
        validation_result = routing_context.get("validation_result")
        validation_info = ""

        if validation_result:
            invalid_properties = validation_result.get("invalid_properties", [])
            invalid_tenants = validation_result.get("invalid_tenants", [])

            if invalid_properties or invalid_tenants:
                validation_info = "\n\nValidation Issues:"

                if invalid_properties:
                    validation_info += "\n- Invalid Properties:"
                    for prop in invalid_properties:
                        entity_name = prop.get("entity_name", prop) if isinstance(prop, dict) else prop
                        suggestions = prop.get("suggestions", []) if isinstance(prop, dict) else []
                        validation_info += f"\n  • '{entity_name}' not found"
                        if suggestions:
                            validation_info += f" (suggestions: {', '.join(suggestions[:3])})"

                if invalid_tenants:
                    validation_info += "\n- Invalid Tenants:"
                    for tenant in invalid_tenants:
                        entity_name = tenant.get("entity_name", tenant) if isinstance(tenant, dict) else tenant
                        suggestions = tenant.get("suggestions", []) if isinstance(tenant, dict) else []
                        validation_info += f"\n  • '{entity_name}' not found"
                        if suggestions:
                            validation_info += f" (suggestions: {', '.join(suggestions[:3])})"

        return f"""
Routing Context:
- Intended intent: {intent}
- Reasoning: {reasoning}
- Missing fields: {missing_fields}
- Ambiguous fields: {ambiguous_fields}
- Candidate values: {candidate_values}
- Extracted entities: {extracted_entities}{validation_info}
"""

    def log_clarification(
        self,
        user_message: str,
        response: ClarificationResponse,
        routing_context: Optional[Dict[str, Any]] = None
    ):
        """Log clarification results for debugging."""
        logger.info("=" * 70)
        logger.info("CLARIFICATION AGENT")
        logger.info("=" * 70)
        logger.info("User Message: %s", user_message)

        if routing_context:
            logger.info("Routing Context: %s", routing_context)

        logger.info("Clarification Type: %s", response.clarification_type)
        logger.info("Missing Info: %s", ", ".join(response.missing_information))
        logger.info("Question: %s", response.clarification_question)

        if response.suggested_examples:
            logger.info("Examples: %s", ", ".join(response.suggested_examples))

        logger.info("Follow-up Context: %s", response.follow_up_context)
        logger.info("=" * 70)


def create_clarification_agent(llm):
    """Factory function to create a ClarificationAgent instance."""
    return ClarificationAgent(llm)
