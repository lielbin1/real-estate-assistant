# Test Execution Planning Agent
#
# Tests the execution planning agent's ability to create execution plans

import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from agents.execution_planning_agent import create_execution_planning_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def test_execution_planning_agent():
    """Test the execution planning agent with various scenarios"""

    # Initialize agent
    logger.info("Initializing Execution Planning Agent...")
    planning_agent = create_execution_planning_agent()
    logger.info("Execution Planning Agent initialized successfully\n")

    # Test scenarios
    test_scenarios = [
        {
            "name": "Property Comparison - Complete",
            "category": "property_comparison",
            "extracted": {
                "property_names": ["Building 17", "Building 180"],
                "metric": "pnl",
                "year": "2025",
                "quarter": None,
                "month": None
            }
        },
        {
            "name": "Property PNL - Missing Property Name",
            "category": "property_pnl",
            "extracted": {
                "property_names": [],
                "metric": "pnl",
                "year": "2025",
                "quarter": "Q1",
                "month": None
            }
        },
        {
            "name": "Portfolio PNL - Complete",
            "category": "portfolio_pnl",
            "extracted": {
                "metric": "revenue",
                "year": "2025",
                "breakdown_by": "property_name"
            }
        },
        {
            "name": "Financial Breakdown - Complete with Top N",
            "category": "financial_breakdown",
            "extracted": {
                "metric": "expenses",
                "breakdown_by": "ledger_category",
                "year": "2025",
                "top_n": 5
            }
        },
        {
            "name": "Tenant Analysis - Needs Validation",
            "category": "tenant_analysis",
            "extracted": {
                "tenant_names": ["ACME Corp", "TechStart Inc"],
                "property_names": ["Building 17"],
                "metric": "revenue",
                "year": "2025"
            }
        },
        {
            "name": "Property PNL - Missing Metric",
            "category": "property_pnl",
            "extracted": {
                "property_names": ["Building 17"],
                "metric": None,
                "year": "2025"
            }
        },
        {
            "name": "Invalid Category",
            "category": "unknown_category",
            "extracted": {
                "property_names": ["Building 17"]
            }
        }
    ]

    # Run tests
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'='*70}")
        print(f"[Test {i}/{len(test_scenarios)}] {scenario['name']}")
        print('='*70)

        try:
            plan = planning_agent.plan(
                category=scenario["category"],
                extracted_entities=scenario["extracted"]
            )

            print(f"✓ Planning successful")
            print(f"\nStatus: {plan.status}")
            print(f"Tool: {plan.tool_name}")
            print(f"Arguments: {plan.tool_arguments}")

            if plan.validation_required:
                print(f"Validation Required: {', '.join(plan.validation_required)}")

            if plan.missing_parameters:
                print(f"Missing Parameters: {', '.join(plan.missing_parameters)}")

            if plan.clarification_needed:
                print(f"Clarification: {plan.clarification_needed}")

            print(f"\nReasoning: {plan.reasoning}")

        except Exception as e:
            print(f"✗ Planning failed: {str(e)}")
            logger.exception(f"Error during planning for scenario: {scenario['name']}")

    print("\n" + "="*70)
    print("✓ Execution Planning Agent testing completed")
    print("="*70)


if __name__ == "__main__":
    test_execution_planning_agent()
