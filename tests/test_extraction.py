# Test Extraction Agent
#
# Tests the extraction agent's ability to extract structured data from queries

import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from agents.extraction_agent import create_extraction_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def test_extraction_agent():
    """Test the extraction agent with various queries"""

    # Initialize LLM and agent
    logger.info("Initializing Extraction Agent...")
    llm = get_llm()
    extraction_agent = create_extraction_agent(llm)
    logger.info("Extraction Agent initialized successfully\n")

    # Test queries
    test_queries = [
        "What's the rent for 123 Main Street?",
        "Show me expenses for Apartment 5B last month",
        "Compare the ROI between Building A and Building C",
        "What are the total expenses for all assets in Q1 2024?",
        "Show me the average rent across all properties",
        "What was the profit for 456 Oak Ave in January 2024?",
        "List all properties with expenses over $5000",
        "Calculate total revenue for the downtown portfolio",
    ]

    # Run tests
    for i, query in enumerate(test_queries, 1):
        print(f"\n[Test {i}/{len(test_queries)}]")
        try:
            extracted = extraction_agent.extract(query)
            print(f"✓ Extraction successful")

            # Print structured data in a nice format
            print("\n--- Extracted Data ---")
            print(f"Query: {query}")
            if extracted.category:
                print(f"Category: {extracted.category}")
            if extracted.scope:
                print(f"Scope: {extracted.scope}")
            if extracted.property_names:
                print(f"Property Names: {', '.join(extracted.property_names)}")
            if extracted.tenant_names:
                print(f"Tenant Names: {', '.join(extracted.tenant_names)}")
            if extracted.metric:
                print(f"Metric: {extracted.metric}")
            if extracted.calculation_type:
                print(f"Calculation: {extracted.calculation_type}")
            if extracted.year:
                print(f"Year: {extracted.year}")
            if extracted.quarter:
                print(f"Quarter: {extracted.quarter}")
            if extracted.month:
                print(f"Month: {extracted.month}")
            if extracted.timeframe_description:
                print(f"Timeframe: {extracted.timeframe_description}")
            if extracted.breakdown_by:
                print(f"Breakdown By: {extracted.breakdown_by}")
            if extracted.top_n:
                print(f"Top N: {extracted.top_n}")
            if extracted.additional_context:
                print(f"Additional Context: {extracted.additional_context}")
            print("---\n")

        except Exception as e:
            print(f"✗ Extraction failed: {str(e)}")
            logger.exception(f"Error during extraction for query: {query}")

    print("="*70)
    print("✓ Extraction Agent testing completed")
    print("="*70)


if __name__ == "__main__":
    test_extraction_agent()
