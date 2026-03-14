# Test Complete Workflow
#
# Tests the end-to-end workflow orchestrator

import sys
import logging
import json
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from graph.orchestrator import create_workflow_orchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def print_result(result: dict):
    """Pretty print the workflow result."""
    print(f"\n{'='*70}")
    print(f"Status: {result['status']}")
    print('='*70)

    if result['status'] == 'success':
        print("\n✓ Query executed successfully!")
        print(f"\nUser Query: {result['user_message']}")
        print(f"Category: {result['category']}")

        execution_result = result['result']

        # Display financial results
        if "total_revenue" in execution_result:
            print(f"\n💰 Total Revenue: ${execution_result['total_revenue']:,.2f}")
        if "total_expenses" in execution_result:
            print(f"💸 Total Expenses: ${execution_result['total_expenses']:,.2f}")
        if "net_profit" in execution_result:
            print(f"📊 Net Profit: ${execution_result['net_profit']:,.2f}")
        if "value" in execution_result:
            metric = execution_result.get('requested_metric', 'Value')
            print(f"\n📈 {metric.title()}: ${execution_result['value']:,.2f}")

        # Property comparison
        if "property_a" in execution_result and "property_b" in execution_result:
            print(f"\n🏢 Comparison Results:")
            print(f"  {execution_result['property_a']}: ${execution_result['value_a']:,.2f}")
            print(f"  {execution_result['property_b']}: ${execution_result['value_b']:,.2f}")
            print(f"  Difference: ${execution_result['difference']:,.2f}")
            if execution_result.get('percentage_difference') is not None:
                print(f"  % Difference: {execution_result['percentage_difference']:.1f}%")

        # Breakdown
        if "categories" in execution_result:
            print(f"\n📋 Top Expense Categories:")
            for i, cat in enumerate(execution_result["categories"][:5], 1):
                print(f"  {i}. {cat['category']}: ${abs(cat['total_expense']):,.2f}")

        if "breakdown" in execution_result and isinstance(execution_result["breakdown"], list):
            print(f"\n🏗️  Property Breakdown:")
            for i, prop in enumerate(execution_result["breakdown"][:5], 1):
                print(f"  {i}. {prop['property_name']}: ${prop['total_profit']:,.2f}")
            if len(execution_result["breakdown"]) > 5:
                print(f"  ... and {len(execution_result['breakdown']) - 5} more properties")

        if "record_count" in execution_result:
            print(f"\n📄 Records: {execution_result['record_count']:,}")

    elif result['status'] == 'needs_clarification':
        print("\n❓ Clarification needed")
        print(f"\nUser Query: {result['user_message']}")

        clarification = result['clarification']
        print(f"\n🤔 Question:")
        print(f"  {clarification['clarification_question']}")

        if clarification.get('suggested_examples'):
            print(f"\n💡 Suggestions:")
            for example in clarification['suggested_examples']:
                print(f"  • {example}")

        if clarification.get('missing_information'):
            print(f"\n⚠️  Missing Information:")
            for info in clarification['missing_information']:
                print(f"  • {info}")

    elif result['status'] == 'error':
        print("\n✗ Error occurred")
        print(f"\nUser Query: {result['user_message']}")
        print(f"Error: {result['error']}")

    print('='*70)


def test_workflow():
    """Test the complete workflow with various queries."""

    # Initialize workflow
    logger.info("Initializing Workflow Orchestrator...")
    llm = get_llm()
    workflow = create_workflow_orchestrator(llm)
    logger.info("Workflow Orchestrator initialized successfully\n")

    # Test queries
    test_queries = [
        # Valid queries that should execute successfully
        "What's the total revenue for Building 17 in 2025?",
        "Compare the P&L of Building 17 and Building 180 in 2025",
        "Show me the top 5 expense categories for 2025",
        "What's the portfolio revenue for 2025?",

        # Query with invalid property (should trigger clarification)
        "What's the revenue for Building 999?",

        # Query with missing information (should trigger clarification)
        "Compare Building 17 with another building",

        # Ambiguous query
        "Show me financial data",
    ]

    # Run tests
    for i, query in enumerate(test_queries, 1):
        print(f"\n\n{'#'*70}")
        print(f"# Test {i}/{len(test_queries)}")
        print(f"{'#'*70}")
        print(f"\nQuery: {query}")

        try:
            result = workflow.process_query(query)
            print_result(result)

        except Exception as e:
            print(f"\n✗ Test failed with exception: {str(e)}")
            logger.exception(f"Error processing query: {query}")

        # Add separator
        print("\n" + "-"*70)

    print(f"\n\n{'='*70}")
    print("✓ Workflow testing completed")
    print('='*70)


if __name__ == "__main__":
    test_workflow()
