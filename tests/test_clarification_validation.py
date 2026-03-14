# Test Clarification Agent with Validation Failures
#
# Tests how the clarification agent handles invalid entities from validation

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


def test_clarification_with_validation():
    """Test clarification agent handling validation failures"""

    # Initialize agent
    logger.info("Initializing Clarification Agent...")
    llm = get_llm()
    clarification_agent = create_clarification_agent(llm)
    logger.info("Clarification Agent initialized successfully\n")

    # Test scenarios
    test_scenarios = [
        {
            "name": "Single Invalid Property",
            "user_message": "What's the P&L for Building 999?",
            "validation_result": {
                "invalid_properties": [
                    {
                        "entity_name": "Building 999",
                        "suggestions": ["Building 17", "Building 180", "Building 234"]
                    }
                ],
                "invalid_tenants": []
            }
        },
        {
            "name": "Multiple Invalid Properties",
            "user_message": "Compare Building ABC with Building XYZ",
            "validation_result": {
                "invalid_properties": [
                    {
                        "entity_name": "Building ABC",
                        "suggestions": ["Building 17", "Building 234"]
                    },
                    {
                        "entity_name": "Building XYZ",
                        "suggestions": ["Building 180"]
                    }
                ],
                "invalid_tenants": []
            }
        },
        {
            "name": "Invalid Tenant",
            "user_message": "Show me revenue from Unknown Company",
            "validation_result": {
                "invalid_properties": [],
                "invalid_tenants": [
                    {
                        "entity_name": "Unknown Company",
                        "suggestions": ["ACME Corp", "TechStart Inc", "Global Industries"]
                    }
                ]
            }
        },
        {
            "name": "Invalid Property and Tenant",
            "user_message": "What does Fake Tenant pay at Building 999?",
            "validation_result": {
                "invalid_properties": [
                    {
                        "entity_name": "Building 999",
                        "suggestions": ["Building 17", "Building 180"]
                    }
                ],
                "invalid_tenants": [
                    {
                        "entity_name": "Fake Tenant",
                        "suggestions": ["ACME Corp", "TechStart Inc"]
                    }
                ]
            }
        },
        {
            "name": "Property with Typo",
            "user_message": "What's the revenue for Buildin 17?",
            "validation_result": {
                "invalid_properties": [
                    {
                        "entity_name": "Buildin 17",
                        "suggestions": ["Building 17", "Building 170"]
                    }
                ],
                "invalid_tenants": []
            }
        }
    ]

    # Run tests
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'='*70}")
        print(f"[Test {i}/{len(test_scenarios)}] {scenario['name']}")
        print('='*70)
        print(f"User Message: {scenario['user_message']}")

        try:
            response = clarification_agent.clarify_validation_failure(
                user_message=scenario["user_message"],
                validation_result=scenario["validation_result"]
            )

            print(f"\n✓ Clarification generated")
            print(f"\nClarification Type: {response.clarification_type}")
            print(f"\nQuestion to User:")
            print(f"  {response.clarification_question}")

            if response.suggested_examples:
                print(f"\nSuggested Examples:")
                for example in response.suggested_examples:
                    print(f"  • {example}")

            if response.missing_information:
                print(f"\nMissing/Invalid Information:")
                for info in response.missing_information:
                    print(f"  • {info}")

            print(f"\nContext: {response.follow_up_context}")

        except Exception as e:
            print(f"✗ Clarification failed: {str(e)}")
            logger.exception(f"Error during clarification for scenario: {scenario['name']}")

    print("\n" + "="*70)
    print("✓ Clarification with Validation testing completed")
    print("="*70)


if __name__ == "__main__":
    test_clarification_with_validation()
