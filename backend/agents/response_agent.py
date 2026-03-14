# Response Agent
#
# Formulates:
# - Final answer
# - Clarification message
# - Error message

import logging
from typing import Optional
from core.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class ResponseAgent:
    """
    Response Agent - Formats structured data into natural language.

    Responsibilities:
    1. Take calculation results
    2. Format them clearly and professionally
    3. Handle errors and edge cases
    4. Provide conversational responses
    """

    def __init__(self, llm):
        self.llm = llm
        self.system_prompt = load_prompt("response_prompt")

    def generate_response(
        self,
        user_message: str,
        calculation_result: Optional[dict] = None,
        error_message: Optional[str] = None,
        clarification: Optional[str] = None
    ) -> str:
        """
        Generate natural language response.

        Args:
            user_message: Original user query
            calculation_result: Results from calculation node
            error_message: Error message if something failed
            clarification: Clarification question if needed

        Returns:
            Natural language response string
        """
        logger.info(f"Response Agent generating response for: {user_message}")

        # Build context
        context = self._build_context(calculation_result, error_message, clarification)

        # Create prompt
        prompt = f"""
{self.system_prompt}

**User Query:** "{user_message}"

**Calculation Results:**
{context}

**Your Task:**
Format these results into a clear, professional response for the user.
If there's an error or clarification needed, communicate that clearly.
"""

        # Get LLM response
        response = self.llm.invoke(prompt)

        # Extract text content
        if hasattr(response, 'content'):
            response_text = response.content
        else:
            response_text = str(response)

        # Log the response
        self.log_response(user_message, response_text)

        return response_text

    def _build_context(
        self,
        calculation_result: Optional[dict],
        error_message: Optional[str],
        clarification: Optional[str]
    ) -> str:
        """Build context string from available information"""

        if clarification:
            return f"""
**Type:** Clarification Needed
**Message:** {clarification}
"""

        if error_message:
            return f"""
**Type:** Error
**Message:** {error_message}
"""

        if calculation_result:
            success = calculation_result.get('success', False)
            calc_type = calculation_result.get('calculation_type', 'unknown')
            data = calculation_result.get('data', {})
            summary = calculation_result.get('summary', '')

            if not success:
                error = calculation_result.get('error', 'Unknown error')
                return f"""
**Type:** Calculation Error
**Message:** {error}
"""

            return f"""
**Type:** {calc_type}
**Success:** Yes
**Summary:** {summary}
**Data:** {data}
"""

        return "**Type:** Unknown - No data available"

    def log_response(self, user_message: str, response: str):
        """Log response for debugging"""
        logger.info("="*70)
        logger.info("RESPONSE AGENT - GENERATED RESPONSE")
        logger.info("="*70)
        logger.info(f"User Message: {user_message}")
        logger.info(f"Response Length: {len(response)} chars")
        logger.info("Response Preview:")
        logger.info(response[:200] + "..." if len(response) > 200 else response)
        logger.info("="*70)


# Factory function to create response agent
def create_response_agent(llm):
    """Create and return a ResponseAgent instance"""
    return ResponseAgent(llm)
