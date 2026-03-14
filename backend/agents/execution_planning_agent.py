# Execution Planning Agent
#
# Translates extracted parameters into executable operations.
#
# Responsibilities:
# 1. Map category + extracted entities → tool selection
# 2. Build tool arguments from extracted entities
# 3. Validate that required parameters are present
# 4. Identify missing information for clarification
# 5. Determine if validation is needed before execution
# 6. Create a structured execution plan

import logging
from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field
from tools.calculation import TOOL_REGISTRY, execute_tool

logger = logging.getLogger(__name__)


class ExecutionPlan(BaseModel):
    """Structured execution plan for a query."""

    status: Literal["ready", "needs_validation", "needs_clarification", "invalid"] = Field(
        description="Execution readiness status"
    )

    tool_name: Optional[str] = Field(
        default=None,
        description="Name of the tool to execute (e.g., 'calculate_pnl', 'compare_properties')"
    )

    tool_arguments: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arguments to pass to the tool"
    )

    validation_required: List[str] = Field(
        default_factory=list,
        description="List of entities that need validation (e.g., ['property_names', 'tenant_names'])"
    )

    missing_parameters: List[str] = Field(
        default_factory=list,
        description="List of required parameters that are missing"
    )

    reasoning: str = Field(
        description="Brief explanation of the execution plan decision"
    )

    clarification_needed: Optional[str] = Field(
        default=None,
        description="What clarification is needed, if any"
    )


class ExecutionPlanningAgent:
    """
    Execution Planning Agent - Plans how to execute a query.

    Receives:
    - category (from router)
    - extracted_entities (from extraction agent)

    Outputs:
    - ExecutionPlan with tool, arguments, validation needs, and status
    """

    # Define tool mapping for each category
    CATEGORY_TO_TOOL = {
        "portfolio_pnl": "calculate_portfolio_pnl",
        "property_pnl": "calculate_property_pnl",
        "property_comparison": "compare_properties",
        "financial_breakdown": "calculate_breakdown",
        "tenant_analysis": "analyze_tenants",
    }

    # Define required parameters for each category
    REQUIRED_PARAMETERS = {
        "portfolio_pnl": {
            "required": ["metric", "time_period"],
            "optional": ["year", "quarter", "month", "breakdown_by"]
        },
        "property_pnl": {
            "required": ["property_names", "metric", "time_period"],
            "optional": ["year", "quarter", "month", "breakdown_by"]
        },
        "property_comparison": {
            "required": ["property_names", "metric", "time_period"],
            "optional": ["year", "quarter", "month"]
        },
        "financial_breakdown": {
            "required": ["metric", "breakdown_by", "time_period"],
            "optional": ["property_names", "year", "quarter", "month", "top_n"]
        },
        "tenant_analysis": {
            "required": ["tenant_names", "time_period"],
            "optional": ["property_names", "year", "quarter", "month", "metric"]
        },
    }

    # Define which entity types need database validation
    VALIDATION_ENTITIES = ["property_names", "tenant_names"]

    def __init__(self):
        """Initialize the Execution Planning Agent."""
        pass

    def plan(
        self,
        category: str,
        extracted_entities: Dict[str, Any]
    ) -> ExecutionPlan:
        """
        Create an execution plan for the given category and extracted entities.

        Args:
            category: The routing category (e.g., "property_pnl")
            extracted_entities: Dictionary of extracted parameters

        Returns:
            ExecutionPlan with tool, arguments, validation needs, and status
        """
        logger.info(f"Planning execution for category: {category}")

        # Determine tool
        tool_name = self.CATEGORY_TO_TOOL.get(category)

        if not tool_name:
            return ExecutionPlan(
                status="invalid",
                reasoning=f"No tool mapped for category: {category}",
                clarification_needed=f"Category '{category}' is not supported"
            )

        # Check required parameters
        param_config = self.REQUIRED_PARAMETERS.get(category, {})
        required_params = param_config.get("required", [])
        missing_params = self._find_missing_parameters(required_params, extracted_entities)

        # Determine entities that need validation
        validation_required = self._determine_validation_needs(extracted_entities)

        # Build tool arguments from extracted entities
        tool_arguments = self._build_tool_arguments(extracted_entities)

        # Determine status
        status = self._determine_status(missing_params, validation_required)

        # Generate reasoning
        reasoning = self._generate_reasoning(
            category, tool_name, missing_params, validation_required
        )

        # Generate clarification message if needed
        clarification_needed = None
        if missing_params:
            clarification_needed = f"Missing required parameters: {', '.join(missing_params)}"

        plan = ExecutionPlan(
            status=status,
            tool_name=tool_name,
            tool_arguments=tool_arguments,
            validation_required=validation_required,
            missing_parameters=missing_params,
            reasoning=reasoning,
            clarification_needed=clarification_needed
        )

        self.log_plan(category, extracted_entities, plan)
        return plan

    def _find_missing_parameters(
        self,
        required_params: List[str],
        extracted_entities: Dict[str, Any]
    ) -> List[str]:
        """Find which required parameters are missing or empty."""
        missing = []
        for param in required_params:
            # time_period is satisfied if any of year/quarter/month is present
            if param == "time_period":
                has_time = any(
                    extracted_entities.get(f) not in (None, "", [])
                    for f in ("year", "quarter", "month")
                )
                if not has_time:
                    missing.append(param)
                continue
            value = extracted_entities.get(param)
            # Check if value is None, empty string, or empty list
            if value is None or value == "" or value == []:
                missing.append(param)
        return missing

    def _determine_validation_needs(
        self,
        extracted_entities: Dict[str, Any]
    ) -> List[str]:
        """Determine which entities need validation against the database."""
        needs_validation = []
        for entity_type in self.VALIDATION_ENTITIES:
            value = extracted_entities.get(entity_type)
            # If the entity is present and non-empty, it needs validation
            if value and (isinstance(value, list) and len(value) > 0 or
                         isinstance(value, str) and value.strip()):
                needs_validation.append(entity_type)
        return needs_validation

    def _build_tool_arguments(
        self,
        extracted_entities: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build tool arguments from extracted entities."""
        # Filter out None and empty values
        arguments = {}
        for key, value in extracted_entities.items():
            if value is not None and value != "" and value != []:
                arguments[key] = value
        return arguments

    def _determine_status(
        self,
        missing_params: List[str],
        validation_required: List[str]
    ) -> Literal["ready", "needs_validation", "needs_clarification", "invalid"]:
        """Determine the execution status based on missing params and validation needs."""
        if missing_params:
            return "needs_clarification"
        elif validation_required:
            return "needs_validation"
        else:
            return "ready"

    def _generate_reasoning(
        self,
        category: str,
        tool_name: str,
        missing_params: List[str],
        validation_required: List[str]
    ) -> str:
        """Generate a reasoning explanation for the execution plan."""
        parts = [f"Category '{category}' maps to tool '{tool_name}'."]

        if missing_params:
            parts.append(f"Missing: {', '.join(missing_params)}.")

        if validation_required:
            parts.append(f"Validation needed for: {', '.join(validation_required)}.")

        if not missing_params and not validation_required:
            parts.append("All required parameters present, ready to execute.")

        return " ".join(parts)

    def execute(self, plan: ExecutionPlan) -> Dict[str, Any]:
        """
        Execute a ready execution plan.

        Args:
            plan: The execution plan to execute

        Returns:
            Dictionary with execution results

        Raises:
            ValueError: If plan is not ready for execution
        """
        if plan.status != "ready":
            raise ValueError(
                f"Cannot execute plan with status '{plan.status}'. "
                f"Plan must have status 'ready'."
            )

        if not plan.tool_name:
            raise ValueError("Cannot execute plan without a tool name")

        logger.info("Executing plan: %s", plan.tool_name)

        result = execute_tool(plan.tool_name, **plan.tool_arguments)

        logger.info("Execution completed for tool: %s", plan.tool_name)
        return result

    def log_plan(
        self,
        category: str,
        extracted_entities: Dict[str, Any],
        plan: ExecutionPlan
    ):
        """Log the execution plan for debugging."""
        logger.info("=" * 70)
        logger.info("EXECUTION PLANNING AGENT")
        logger.info("=" * 70)
        logger.info(f"Category: {category}")
        logger.info(f"Extracted Entities: {extracted_entities}")
        logger.info(f"Status: {plan.status}")
        logger.info(f"Tool: {plan.tool_name}")
        logger.info(f"Tool Arguments: {plan.tool_arguments}")
        logger.info(f"Validation Required: {plan.validation_required}")
        logger.info(f"Missing Parameters: {plan.missing_parameters}")
        logger.info(f"Reasoning: {plan.reasoning}")
        if plan.clarification_needed:
            logger.info(f"Clarification Needed: {plan.clarification_needed}")
        logger.info("=" * 70)


def create_execution_planning_agent():
    """Factory function to create an ExecutionPlanningAgent instance."""
    return ExecutionPlanningAgent()
