# Workflow Orchestrator
#
# Connects all agents in the proper flow:
# User Query → Router → Extraction → Planning → Validation → Clarification → Execution

import logging
from typing import Dict, Any, Optional, Literal
from pydantic import BaseModel, Field

from agents.router_agent import create_router_agent
from agents.extraction_agent import create_extraction_agent
from agents.execution_planning_agent import create_execution_planning_agent
from agents.validation_agent import create_validation_agent
from agents.clarification_agent import create_clarification_agent
from agents.response_agent import create_response_agent

logger = logging.getLogger(__name__)


class WorkflowState(BaseModel):
    """State that gets passed through the workflow."""

    # User input
    user_message: str = Field(description="Current user message (may be a follow-up)")
    original_message: Optional[str] = Field(default=None, description="The first user message that started this flow")

    # Routing
    category: Optional[str] = Field(default=None, description="Routing category")
    routing_decision: Optional[Dict[str, Any]] = Field(default=None)

    # Extraction
    extracted_entities: Optional[Dict[str, Any]] = Field(default=None)

    # Planning
    execution_plan: Optional[Dict[str, Any]] = Field(default=None)

    # Validation
    validation_result: Optional[Dict[str, Any]] = Field(default=None)

    # Clarification
    clarification_response: Optional[Dict[str, Any]] = Field(default=None)

    # Execution
    execution_result: Optional[Dict[str, Any]] = Field(default=None)
    response_text: Optional[str] = Field(default=None)

    # Workflow control
    next_step: Literal[
        "route",
        "extract",
        "plan",
        "validate",
        "clarify",
        "execute",
        "respond_unsupported",
        "complete",
        "error"
    ] = Field(default="route")

    error: Optional[str] = Field(default=None)


class WorkflowOrchestrator:
    """
    Orchestrates the flow between all agents.

    Flow:
    1. Route → Classify intent
    2. Extract → Extract entities
    3. Plan → Create execution plan
    4. Validate (if needed) → Validate entities
    5. Clarify (if needed) → Ask user for clarification
    6. Execute → Run the tool and return results
    """

    def __init__(self, llm):
        """
        Initialize the workflow with all agents.

        Args:
            llm: Language model instance
        """
        self.router_agent = create_router_agent(llm)
        self.extraction_agent = create_extraction_agent(llm)
        self.planning_agent = create_execution_planning_agent()
        self.validation_agent = create_validation_agent()
        self.clarification_agent = create_clarification_agent(llm)
        self.response_agent = create_response_agent(llm)

        logger.info("Workflow Orchestrator initialized with all agents")

    def process_query(
        self,
        user_message: str,
        conversation_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a user query through the complete workflow.

        Args:
            user_message: User's query
            conversation_context: Optional context from previous turn (for follow-ups)

        Returns:
            Dictionary with final result or clarification request
        """
        logger.info("=" * 70)
        logger.info("WORKFLOW ORCHESTRATOR - Processing Query")
        logger.info("=" * 70)
        logger.info(f"User Query: {user_message}")

        # If we have conversation context, this is a follow-up response
        if conversation_context:
            logger.info("Resuming from previous context (follow-up detected)")
            state = self._resume_from_context(user_message, conversation_context)
        else:
            # Initialize new state
            state = WorkflowState(user_message=user_message, original_message=user_message, next_step="route")

        # Execute workflow steps
        while state.next_step != "complete" and state.next_step != "error":
            if state.next_step == "route":
                state = self._route(state)
            elif state.next_step == "extract":
                state = self._extract(state)
            elif state.next_step == "plan":
                state = self._plan(state)
            elif state.next_step == "validate":
                state = self._validate(state)
            elif state.next_step == "clarify":
                state = self._clarify(state)
            elif state.next_step == "execute":
                state = self._execute(state)
            elif state.next_step == "respond_unsupported":
                state = self._respond_unsupported(state)
            else:
                state.error = f"Unknown step: {state.next_step}"
                state.next_step = "error"

        # Return final result
        return self._format_final_result(state)

    def _resume_from_context(
        self,
        user_message: str,
        conversation_context: Dict[str, Any]
    ) -> WorkflowState:
        """
        Resume workflow from previous conversation context.

        This handles follow-up responses where the user answers a clarification question.

        Args:
            user_message: User's follow-up message
            conversation_context: Context from previous turn

        Returns:
            WorkflowState with context restored
        """
        logger.info("Restoring conversation context...")

        category = conversation_context.get("category")

        # If previous turn had no clear category, re-route with the combined query
        if category == "clarification_needed" or not category:
            original_message = conversation_context.get("original_message", "")
            combined = f"{original_message} {user_message}".strip() if original_message else user_message
            logger.info(f"No valid category from context, re-routing combined query: {combined}")
            state = WorkflowState(user_message=combined, next_step="route")
            return state

        # Restore state from context
        state = WorkflowState(
            user_message=user_message,
            original_message=conversation_context.get("original_message", user_message),
            category=category,
            extracted_entities=(conversation_context.get("extracted_entities") or {}).copy(),
        )

        validation_result = conversation_context.get("validation_result")

        # If clarification was for a validation failure, use simple merge heuristic
        if validation_result and validation_result.get("status") == "invalid":
            state.extracted_entities = self._merge_follow_up(
                user_message=user_message,
                previous_entities=state.extracted_entities,
                validation_result=validation_result,
            )
        else:
            # Run extraction on the follow-up so the LLM interprets the answer,
            # then fill in any missing fields from the existing entities
            follow_up_extracted = self.extraction_agent.extract(
                user_message=user_message,
                routing_context={"category": category}
            )
            follow_up_dict = follow_up_extracted.model_dump()

            # Merge: existing entities take priority; follow-up fills in missing fields
            merged = state.extracted_entities.copy()
            for key, value in follow_up_dict.items():
                if value and not merged.get(key):
                    merged[key] = value
            state.extracted_entities = merged
            logger.info(f"Merged follow-up extraction into entities: {state.extracted_entities}")

        # Skip routing, go directly to planning
        state.next_step = "plan"

        logger.info(f"Resumed with category: {state.category}")
        logger.info(f"Merged entities: {state.extracted_entities}")

        return state

    def _infer_category(self, extracted) -> str:
        """Infer routing category from extracted entities when router was uncertain."""
        tenant_names = extracted.tenant_names or []
        property_names = extracted.property_names or []
        breakdown_by = extracted.breakdown_by

        if tenant_names:
            return "tenant_analysis"
        if len(property_names) >= 2:
            return "property_comparison"
        if len(property_names) == 1:
            return "property_pnl"
        if breakdown_by:
            return "financial_breakdown"
        return "portfolio_pnl"

    def _merge_follow_up(
        self,
        user_message: str,
        previous_entities: Dict[str, Any],
        validation_result: Optional[Dict[str, Any]] = None,
        clarification_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Merge a follow-up message with previous extracted entities.

        For example:
        - Previous: {"property_names": ["Building 999"], "metric": "pnl"}
        - Clarification asked: "Did you mean Building 17 or Building 180?"
        - User responds: "Building 17"
        - Merged: {"property_names": ["Building 17"], "metric": "pnl"}

        Args:
            user_message: The follow-up message
            previous_entities: Previously extracted entities
            validation_result: Previous validation result (if any)

        Returns:
            Merged entities dictionary
        """
        merged = previous_entities.copy()

        # If there was a validation failure, the user is likely providing a valid entity
        if validation_result and validation_result.get("status") == "invalid":
            invalid_properties = validation_result.get("invalid_properties", [])
            invalid_tenants = validation_result.get("invalid_tenants", [])

            if invalid_properties:
                merged["property_names"] = [user_message.strip()]
                logger.info(f"Replaced invalid property with: {user_message.strip()}")
            elif invalid_tenants:
                merged["tenant_names"] = [user_message.strip()]
                logger.info(f"Replaced invalid tenant with: {user_message.strip()}")

        # Use clarification_type to precisely route the user's answer
        elif clarification_type in ("missing_property", "ambiguous_property", "missing_comparison_target"):
            merged["property_names"] = [user_message.strip()]
            logger.info(f"Set property from clarification answer: {user_message.strip()}")
        elif clarification_type in ("missing_tenant", "ambiguous_entity"):
            merged["tenant_names"] = [user_message.strip()]
            logger.info(f"Set tenant from clarification answer: {user_message.strip()}")

        return merged

    def _route(self, state: WorkflowState) -> WorkflowState:
        """Step 1: Route the query."""
        logger.info("\n[Step 1: ROUTING]")

        try:
            decision = self.router_agent.route(state.user_message)

            state.category = decision.category
            state.routing_decision = decision.model_dump()

            # Determine next step based on routing
            if decision.next_agent == "clarification_agent":
                # Still extract first — captures what we can, infers real category
                state.next_step = "extract"
            elif decision.next_agent == "error_handler":
                state.next_step = "respond_unsupported"
            else:  # extraction_agent
                state.next_step = "extract"

            logger.info(f"Routed to category: {decision.category}")
            logger.info(f"Next step: {state.next_step}")

        except Exception as e:
            logger.error(f"Routing failed: {str(e)}")
            state.error = f"Routing error: {str(e)}"
            state.next_step = "error"

        return state

    def _extract(self, state: WorkflowState) -> WorkflowState:
        """Step 2: Extract entities from the query."""
        logger.info("\n[Step 2: EXTRACTION]")

        try:
            extracted = self.extraction_agent.extract(
                user_message=state.user_message,
                routing_context={"category": state.category}
            )

            # Convert ExtractedData to dict
            state.extracted_entities = extracted.model_dump()

            # If category is still unclear, infer from what was extracted
            if state.category == "clarification_needed":
                state.category = self._infer_category(extracted)
                logger.info(f"Inferred category from entities: {state.category}")

            state.next_step = "plan"
            logger.info("Extraction completed, moving to planning")

        except Exception as e:
            logger.error(f"Extraction failed: {str(e)}")
            state.error = f"Extraction error: {str(e)}"
            state.next_step = "error"

        return state

    def _plan(self, state: WorkflowState) -> WorkflowState:
        """Step 3: Create execution plan."""
        logger.info("\n[Step 3: EXECUTION PLANNING]")

        try:
            plan = self.planning_agent.plan(
                category=state.category,
                extracted_entities=state.extracted_entities
            )

            state.execution_plan = plan.model_dump()

            # Determine next step based on plan status
            # If validation was already done and succeeded, skip re-validation
            if plan.status == "needs_validation":
                # Check if we already validated successfully
                if state.validation_result and state.validation_result.get("can_proceed"):
                    logger.info("Validation already completed successfully, proceeding to execution")
                    # Update plan status to ready
                    state.execution_plan["status"] = "ready"
                    state.next_step = "execute"
                else:
                    state.next_step = "validate"
            elif plan.status == "needs_clarification":
                state.next_step = "clarify"
            elif plan.status == "ready":
                state.next_step = "execute"
            else:  # invalid
                state.error = f"Invalid execution plan: {plan.reasoning}"
                state.next_step = "error"

            logger.info(f"Plan status: {plan.status}")
            logger.info(f"Next step: {state.next_step}")

        except Exception as e:
            logger.error(f"Planning failed: {str(e)}")
            state.error = f"Planning error: {str(e)}"
            state.next_step = "error"

        return state

    def _validate(self, state: WorkflowState) -> WorkflowState:
        """Step 4: Validate entities against database."""
        logger.info("\n[Step 4: VALIDATION]")

        try:
            # Extract property and tenant names from extracted entities
            property_names = state.extracted_entities.get("property_names")
            tenant_names = state.extracted_entities.get("tenant_names")

            validation_result = self.validation_agent.validate(
                property_names=property_names,
                tenant_names=tenant_names
            )

            state.validation_result = validation_result.model_dump()

            # Determine next step based on validation result
            if validation_result.status == "invalid":
                # All entities invalid - need clarification
                state.next_step = "clarify"
            elif validation_result.can_proceed:
                # For comparison, ALL properties must be valid — partial is not enough
                if (
                    state.category == "property_comparison"
                    and validation_result.invalid_properties
                ):
                    state.next_step = "clarify"
                else:
                    # Valid or partial - can execute
                    # Update extracted entities to only include valid ones
                    if validation_result.valid_properties:
                        state.extracted_entities["property_names"] = validation_result.valid_properties
                    if validation_result.valid_tenants:
                        state.extracted_entities["tenant_names"] = validation_result.valid_tenants

                    # Re-plan with validated entities to get execution plan
                    # But mark that validation is complete to avoid re-validation
                    state.next_step = "plan"
            else:
                state.next_step = "clarify"

            logger.info(f"Validation status: {validation_result.status}")
            logger.info(f"Can proceed: {validation_result.can_proceed}")
            logger.info(f"Next step: {state.next_step}")

        except Exception as e:
            logger.error(f"Validation failed: {str(e)}")
            state.error = f"Validation error: {str(e)}"
            state.next_step = "error"

        return state

    def _clarify(self, state: WorkflowState) -> WorkflowState:
        """Step 5: Generate clarification question."""
        logger.info("\n[Step 5: CLARIFICATION]")

        try:
            # Build routing context for clarification
            routing_context = {
                "intent": state.category,
                "reasoning": state.routing_decision.get("reasoning") if state.routing_decision else "",
                "extracted_entities": state.extracted_entities,
                "missing_fields": state.execution_plan.get("missing_parameters", []) if state.execution_plan else [],
            }

            # Add validation result if we're clarifying after validation
            if state.validation_result:
                routing_context["validation_result"] = state.validation_result

            clarification = self.clarification_agent.clarify(
                user_message=state.user_message,
                routing_context=routing_context
            )

            state.clarification_response = clarification.model_dump()
            state.next_step = "complete"  # Wait for user response

            logger.info(f"Clarification type: {clarification.clarification_type}")
            logger.info(f"Question: {clarification.clarification_question}")

        except Exception as e:
            logger.error(f"Clarification failed: {str(e)}")
            state.error = f"Clarification error: {str(e)}"
            state.next_step = "error"

        return state

    def _execute(self, state: WorkflowState) -> WorkflowState:
        """Step 6: Execute the tool."""
        logger.info("\n[Step 6: EXECUTION]")

        try:
            # Recreate ExecutionPlan from dict
            from agents.execution_planning_agent import ExecutionPlan
            plan = ExecutionPlan(**state.execution_plan)

            result = self.planning_agent.execute(plan)
            state.execution_result = result

            # Generate friendly natural language response
            state.response_text = self.response_agent.generate_response(
                user_message=state.user_message,
                calculation_result={
                    "success": True,
                    "calculation_type": state.category,
                    "data": result,
                    "summary": ""
                }
            )

            state.next_step = "complete"
            logger.info("Execution completed successfully")

        except Exception as e:
            logger.error(f"Execution failed: {str(e)}")
            state.error = f"Execution error: {str(e)}"
            state.next_step = "error"

        return state

    def _respond_unsupported(self, state: WorkflowState) -> WorkflowState:
        """Handle unsupported queries with a friendly LLM response."""
        logger.info("\n[UNSUPPORTED QUERY - Generating friendly response]")

        try:
            message = self.response_agent.generate_response(
                user_message=state.user_message,
                error_message="out_of_scope"
            )
            state.execution_result = {"unsupported_message": message}
            state.next_step = "complete"
        except Exception as e:
            logger.error(f"Unsupported handler failed: {str(e)}")
            state.execution_result = {
                "unsupported_message": (
                    "I'm specialized in real estate property management tasks. "
                    "How can I help you with your properties?"
                )
            }
            state.next_step = "complete"

        return state

    def _format_final_result(self, state: WorkflowState) -> Dict[str, Any]:
        """Format the final result for the user."""
        logger.info("\n[WORKFLOW COMPLETE]")
        logger.info("=" * 70)

        if state.next_step == "error":
            return {
                "status": "error",
                "error": state.error,
                "user_message": state.user_message
            }

        elif state.clarification_response:
            return {
                "status": "needs_clarification",
                "clarification": state.clarification_response,
                "user_message": state.user_message,
                "context": {
                    "category": state.category,
                    "extracted_entities": state.extracted_entities,
                    "validation_result": state.validation_result,
                    "original_message": state.user_message,
                    "clarification_type": state.clarification_response.get("clarification_type") if state.clarification_response else None
                }
            }

        elif state.execution_result:
            if "unsupported_message" in state.execution_result:
                return {
                    "status": "unsupported",
                    "message": state.execution_result["unsupported_message"],
                    "user_message": state.user_message
                }
            return {
                "status": "success",
                "result": state.execution_result,
                "response": state.response_text,
                "user_message": state.user_message,
                "category": state.category,
                "extracted_entities": state.extracted_entities
            }

        else:
            return {
                "status": "incomplete",
                "error": "Workflow did not complete properly",
                "user_message": state.user_message
            }


def create_workflow_orchestrator(llm):
    """Factory function to create a WorkflowOrchestrator instance."""
    return WorkflowOrchestrator(llm)
