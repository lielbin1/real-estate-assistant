# Test Complete Execution Flow
#
# Tests the complete flow: planning → execution

import sys
import logging
import json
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


def test_execution_flow():
    """Test the complete execution flow: planning and execution"""

    # Initialize agent
    logger.info("Initializing Execution Planning Agent...")
    planning_agent = create_execution_planning_agent()
    logger.info("Execution Planning Agent initialized successfully\n")

    # Test scenarios
    test_scenarios = [
        {
            "name": "Portfolio PNL - Revenue",
            "category": "portfolio_pnl",
            "extracted": {
                "metric": "revenue",
                "year": "2025",
            }
        },
        {
            "name": "Property PNL - Single Property",
            "category": "property_pnl",
            "extracted": {
                "property_names": ["Building 17"],
                "metric": "pnl",
                "year": "2025",
            }
        },
        {
            "name": "Property Comparison",
            "category": "property_comparison",
            "extracted": {
                "property_names": ["Building 17", "Building 180"],
                "metric": "pnl",
                "year": "2025",
            }
        },
        {
            "name": "Financial Breakdown - Top 5 Expenses",
            "category": "financial_breakdown",
            "extracted": {
                "metric": "expenses",
                "breakdown_by": "ledger_category",
                "year": "2025",
                "top_n": 5
            }
        },
        {
            "name": "Portfolio PNL - With Property Breakdown",
            "category": "portfolio_pnl",
            "extracted": {
                "metric": "pnl",
                "year": "2025",
                "breakdown_by": "property_name"
            }
        }
    ]

    # Run tests
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'='*70}")
        print(f"[Test {i}/{len(test_scenarios)}] {scenario['name']}")
        print('='*70)

        try:
            # 1. Create execution plan
            plan = planning_agent.plan(
                category=scenario["category"],
                extracted_entities=scenario["extracted"]
            )

            print(f"\n✓ Plan created")
            print(f"  Status: {plan.status}")
            print(f"  Tool: {plan.tool_name}")
            print(f"  Arguments: {json.dumps(plan.tool_arguments, indent=2)}")

            # 2. Execute if ready
            if plan.status == "ready":
                print(f"\n⚙ Executing tool...")
                result = planning_agent.execute(plan)

                # Display results
                if "error" in result:
                    print(f"\n✗ Execution error: {result['error']}")
                else:
                    print(f"\n✓ Execution successful")
                    print(f"\nResults:")

                    # Format output based on tool type
                    if "total_revenue" in result:
                        print(f"  Total Revenue: ${result['total_revenue']:,.2f}")
                    if "total_expenses" in result:
                        print(f"  Total Expenses: ${result['total_expenses']:,.2f}")
                    if "net_profit" in result:
                        print(f"  Net Profit: ${result['net_profit']:,.2f}")
                    if "value" in result:
                        print(f"  {result.get('requested_metric', 'Value')}: ${result['value']:,.2f}")
                    if "record_count" in result:
                        print(f"  Records: {result['record_count']:,}")

                    # Property comparison
                    if "property_a" in result and "property_b" in result:
                        print(f"  {result['property_a']}: ${result['value_a']:,.2f}")
                        print(f"  {result['property_b']}: ${result['value_b']:,.2f}")
                        print(f"  Difference: ${result['difference']:,.2f}")
                        if result.get('percentage_difference') is not None:
                            print(f"  % Difference: {result['percentage_difference']:.1f}%")

                    # Breakdown
                    if "categories" in result:
                        print(f"  Top Expense Categories:")
                        for cat in result["categories"][:5]:
                            print(f"    • {cat['category']}: ${abs(cat['total_expense']):,.2f}")

                    if "breakdown" in result and isinstance(result["breakdown"], list):
                        print(f"  Property Breakdown ({len(result['breakdown'])} properties):")
                        for prop in result["breakdown"][:5]:
                            print(f"    • {prop['property_name']}: ${prop['total_profit']:,.2f}")
                        if len(result["breakdown"]) > 5:
                            print(f"    ... and {len(result['breakdown']) - 5} more")

            else:
                print(f"\n⚠ Cannot execute - Status: {plan.status}")
                if plan.missing_parameters:
                    print(f"  Missing: {', '.join(plan.missing_parameters)}")
                if plan.validation_required:
                    print(f"  Validation needed: {', '.join(plan.validation_required)}")

        except Exception as e:
            print(f"\n✗ Test failed: {str(e)}")
            logger.exception(f"Error during test: {scenario['name']}")

    print("\n" + "="*70)
    print("✓ Execution Flow testing completed")
    print("="*70)


if __name__ == "__main__":
    test_execution_flow()
