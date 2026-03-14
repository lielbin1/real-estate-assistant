# Test Validation Agent
#
# Tests the validation agent's ability to validate entities against the database

import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from agents.validation_agent import create_validation_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def test_validation_agent():
    """Test the validation agent with various scenarios"""

    # Initialize agent
    logger.info("Initializing Validation Agent...")
    validation_agent = create_validation_agent(
        fuzzy_match_threshold=0.6,
        max_suggestions=3
    )
    logger.info("Validation Agent initialized successfully\n")

    # Test scenarios
    test_scenarios = [
        {
            "name": "Valid Properties",
            "properties": ["Building 17", "Building 180"],
            "tenants": None
        },
        {
            "name": "Invalid Property with Typo",
            "properties": ["Buildin 17"],  # Missing 'g'
            "tenants": None
        },
        {
            "name": "Mix of Valid and Invalid Properties",
            "properties": ["Building 17", "NonExistent Building", "Building 180"],
            "tenants": None
        },
        {
            "name": "Valid Tenants",
            "properties": None,
            "tenants": ["ACME Corp", "TechStart Inc"]
        },
        {
            "name": "Invalid Tenant",
            "properties": None,
            "tenants": ["Unknown Company"]
        },
        {
            "name": "Mix of Properties and Tenants",
            "properties": ["Building 17"],
            "tenants": ["ACME Corp"]
        },
        {
            "name": "All Invalid",
            "properties": ["Fake Building 1", "Fake Building 2"],
            "tenants": ["Fake Tenant"]
        },
        {
            "name": "Empty Lists",
            "properties": [],
            "tenants": []
        }
    ]

    # Run tests
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'='*70}")
        print(f"[Test {i}/{len(test_scenarios)}] {scenario['name']}")
        print('='*70)

        try:
            result = validation_agent.validate(
                property_names=scenario["properties"],
                tenant_names=scenario["tenants"]
            )

            print(f"✓ Validation completed")
            print(f"\nStatus: {result.status}")
            print(f"Can Proceed: {result.can_proceed}")

            if result.valid_properties:
                print(f"\nValid Properties ({len(result.valid_properties)}):")
                for prop in result.valid_properties:
                    print(f"  ✓ {prop}")

            if result.invalid_properties:
                print(f"\nInvalid Properties ({len(result.invalid_properties)}):")
                for prop in result.invalid_properties:
                    print(f"  ✗ {prop.entity_name}")
                    if prop.suggestions:
                        print(f"    Did you mean: {', '.join(prop.suggestions)}?")

            if result.valid_tenants:
                print(f"\nValid Tenants ({len(result.valid_tenants)}):")
                for tenant in result.valid_tenants:
                    print(f"  ✓ {tenant}")

            if result.invalid_tenants:
                print(f"\nInvalid Tenants ({len(result.invalid_tenants)}):")
                for tenant in result.invalid_tenants:
                    print(f"  ✗ {tenant.entity_name}")
                    if tenant.suggestions:
                        print(f"    Did you mean: {', '.join(tenant.suggestions)}?")

            if result.clarification_message:
                print(f"\nClarification Message:")
                print(f"  {result.clarification_message}")

            print(f"\nReasoning: {result.reasoning}")

        except Exception as e:
            print(f"✗ Validation failed: {str(e)}")
            logger.exception(f"Error during validation for scenario: {scenario['name']}")

    print("\n" + "="*70)
    print("✓ Validation Agent testing completed")
    print("="*70)


if __name__ == "__main__":
    test_validation_agent()
