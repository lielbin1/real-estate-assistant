# Test Router Agent
#
# Test the Router Agent with various sample queries

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from config.logging_config import setup_logging
from agents.router_agent import create_router_agent


def test_router():
    """Test the Router Agent with sample queries"""

    # Setup logging
    setup_logging(log_level="INFO")

    # Initialize LLM and Router Agent
    llm = get_llm()
    router = create_router_agent(llm)

    # Sample test queries
    test_queries = [
        "What's the rent for 123 Main Street?",
        "Calculate the profit and loss for 456 Oak Avenue",
        "Show me all properties",
        "Compare expenses for 123 Main St and 456 Oak Ave",
        "What's the rent?",  # Missing property - should need clarification
        "Tell me a joke",  # Unsupported
        "What's the weather today?",  # Unsupported
        "Show me the total expenses for all assets",
        "What are the property details for apartment 5B?",
    ]

    print("\n" + "="*70)
    print("🧪 TESTING ROUTER AGENT")
    print("="*70 + "\n")

    for i, query in enumerate(test_queries, 1):
        print(f"\n[Test {i}/{len(test_queries)}]")
        try:
            decision = router.route(query)
            print(f"✓ Routing successful")
        except Exception as e:
            print(f"✗ Error: {e}")

    print("\n" + "="*70)
    print("✓ Router Agent testing completed")
    print("="*70 + "\n")


if __name__ == "__main__":
    test_router()
