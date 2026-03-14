# Test Clarification Agent
#
# Tests the clarification agent's ability to ask for missing information

import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from agents.clarification_agent import create_clarification_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def test_clarification_agent():
    """Test the clarification agent with ambiguous queries"""

    # Initialize LLM and agent
    logger.info("Initializing Clarification Agent...")
    llm = get_llm()
    clarification_agent = create_clarification_agent(llm)
    logger.info("Clarification Agent initialized successfully\n")

    # Test queries - all missing some information
    test_queries = [
        "What is the rent?",  # Missing: which property?
        "Show me expenses",  # Missing: which property? which timeframe?
        "What is the price difference?",  # Missing: compare which properties?
        "Compare them",  # Ambiguous: which properties?
        "Last month",  # Missing: what metric? which property?
        "Show me data for Building A",  # Missing: what specific data?
        "What's the total?",  # Missing: total of what? for which properties?
        "Calculate ROI",  # Missing: for which property? which time period?
    ]

    # Run tests
    for i, query in enumerate(test_queries, 1):
        print(f"\n[Test {i}/{len(test_queries)}]")
        try:
            response = clarification_agent.clarify(query)
            print(f"✓ Clarification successful")

            # Print clarification details
            print("\n--- Clarification Response ---")
            print(f"Query: {query}")
            print(f"Type: {response.clarification_type}")
            print(f"Missing: {', '.join(response.missing_information)}")
            print(f"\nQuestion to User:")
            print(f"  {response.clarification_question}")
            if response.suggested_examples:
                print(f"\nExamples:")
                for example in response.suggested_examples:
                    print(f"  - {example}")
            print(f"\nContext: {response.context_for_next_query}")
            print("---\n")

        except Exception as e:
            print(f"✗ Clarification failed: {str(e)}")
            logger.exception(f"Error during clarification for query: {query}")

    print("="*70)
    print("✓ Clarification Agent testing completed")
    print("="*70)


if __name__ == "__main__":
    test_clarification_agent()
