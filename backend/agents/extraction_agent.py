# Extraction Agent
#
# Extracts:
# - addresses
# - timeframe
# - metric
# - scope: single property / multiple / all assets

import logging
from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from core.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class ExtractedData(BaseModel):
    """Structured data extracted from user query."""

    category: Optional[Literal[
        "portfolio_pnl",
        "property_pnl",
        "property_comparison",
        "financial_breakdown",
        "tenant_analysis"
    ]] = Field(
        default=None,
        description="Routing category from the router, if available"
    )

    property_names: List[str] = Field(
        default_factory=list,
        description="Property names mentioned in the query, such as 'Building 17' or 'Building 180'"
    )

    tenant_names: List[str] = Field(
        default_factory=list,
        description="Tenant names mentioned in the query"
    )

    metric: Optional[Literal["pnl", "profit", "revenue", "expenses"]] = Field(
        default=None,
        description="Main financial metric requested"
    )

    year: Optional[str] = Field(
        default=None,
        description="Year mentioned in the query, e.g. '2025'"
    )

    quarter: Optional[str] = Field(
        default=None,
        description="Quarter mentioned in the query, e.g. '2025-Q1'"
    )

    month: Optional[str] = Field(
        default=None,
        description="Month mentioned in the query, e.g. '2025-M01'"
    )

    timeframe_description: Optional[str] = Field(
        default=None,
        description="Original natural language time expression, e.g. 'this year', 'last quarter'"
    )

    scope: Optional[Literal["single_property", "multiple_properties", "all_assets"]] = Field(
        default=None,
        description="Scope of the request"
    )

    breakdown_by: Optional[Literal[
        "ledger_type",
        "ledger_group",
        "ledger_category",
        "ledger_description",
        "property_name",
        "tenant_name"
    ]] = Field(
        default=None,
        description="Field to group by for breakdown queries"
    )

    top_n: Optional[int] = Field(
        default=None,
        description="Top N requested, e.g. 5 in 'top 5 expense categories'"
    )

    calculation_type: Optional[Literal["total", "comparison", "breakdown"]] = Field(
        default=None,
        description="Type of calculation requested"
    )

    additional_context: Optional[str] = Field(
        default=None,
        description="Any extra relevant context from the query"
    )

class ExtractionAgent:
    """
    Extraction Agent - Extracts structured information from user queries.

    Responsibilities:
    1. Extract property addresses/identifiers
    2. Extract date ranges and timeframes
    3. Extract financial metrics and calculation types
    4. Determine query scope (single/multiple/all)
    """

    def __init__(self, llm):
        self.llm = llm
        # Use withStructuredOutput to get Pydantic model directly
        self.structured_llm = llm.with_structured_output(ExtractedData)
        self.system_prompt = load_prompt("extraction_prompt")

    def extract(self, user_message: str, routing_context: dict = None) -> ExtractedData:
        """
        Extract structured data from user message.

        Args:
            user_message: The user's query
            routing_context: Optional context from router (category, etc.)

        Returns:
            ExtractedData object with structured extracted information
        """
        logger.info(f"Extraction Agent received message: {user_message}")

        # Create the prompt for extraction
        prompt = f""" {self.system_prompt}

            User Query: "{user_message}"

            Extract the structured information needed to answer this query.

            Focus on:
            1. Property names
            2. Tenant names
            3. Financial metric requested
            4. Time filters mentioned (year, quarter, month, or natural language timeframe)
            5. Scope of the query
            6. Breakdown dimension if relevant
            7. Top N if requested
            8. Calculation type

            Use null or empty lists for information not present in the query.
            Do not invent unsupported fields such as addresses or asset prices.
            """

        # Get structured output from LLM
        extracted = self.structured_llm.invoke(prompt)

        # Log the extraction results
        self.log_extraction(user_message, extracted)

        return extracted


    def log_extraction(self, user_message: str, extracted: ExtractedData):
        """Log extraction results for debugging"""
        logger.info("="*70)
        logger.info("EXTRACTION AGENT - EXTRACTION RESULTS")
        logger.info("="*70)
        logger.info(f"User Message: {user_message}")
        logger.info(f"Category: {extracted.category or 'None'}")
        logger.info(f"Scope: {extracted.scope or 'None'}")
        logger.info(f"Property Names: {extracted.property_names if extracted.property_names else 'None'}")
        logger.info(f"Tenant Names: {extracted.tenant_names if extracted.tenant_names else 'None'}")
        logger.info(f"Metric: {extracted.metric or 'None'}")
        logger.info(f"Calculation Type: {extracted.calculation_type or 'None'}")
        logger.info(f"Year: {extracted.year or 'None'}")
        logger.info(f"Quarter: {extracted.quarter or 'None'}")
        logger.info(f"Month: {extracted.month or 'None'}")
        if extracted.timeframe_description:
            logger.info(f"Timeframe Description: {extracted.timeframe_description}")
        if extracted.breakdown_by:
            logger.info(f"Breakdown By: {extracted.breakdown_by}")
        if extracted.top_n:
            logger.info(f"Top N: {extracted.top_n}")
        if extracted.additional_context:
            logger.info(f"Additional Context: {extracted.additional_context}")
        logger.info("="*70)


# Factory function to create extraction agent
def create_extraction_agent(llm):
    """Create and return an ExtractionAgent instance"""
    return ExtractionAgent(llm)
