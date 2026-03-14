# Test Conversation Context
#
# Tests the workflow's ability to handle follow-up responses using conversation context

import sys
import logging
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from graph.orchestrator import create_workflow_orchestrator

# Configure logging
logging.basicConfig(
    level=logging.WARNING,  # Reduce noise
    format='%(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_conversation_context():
    """Test multi-turn conversation with context."""

    print("\n" + "="*70)
    print("  Conversation Context Test")
    print("="*70)

    # Initialize workflow
    print("\nInitializing workflow...", flush=True)
    llm = get_llm()
    workflow = create_workflow_orchestrator(llm)
    print("✓ Ready\n")

    # Test scenario: User provides invalid property, then corrects it
    test_scenarios = [
        {
            "name": "Invalid Property → Clarification → Correction",
            "turns": [
                {
                    "user_input": "What's the revenue for Building 999 in 2025?",
                    "expected_status": "needs_clarification",
                    "description": "User asks about non-existent property"
                },
                {
                    "user_input": "Building 17",
                    "expected_status": "success",
                    "description": "User provides valid property name",
                    "use_context": True
                }
            ]
        },
        {
            "name": "Invalid Tenant → Clarification → Correction",
            "turns": [
                {
                    "user_input": "What revenue did Fake Tenant generate in 2025?",
                    "expected_status": "needs_clarification",
                    "description": "User asks about non-existent tenant"
                },
                {
                    "user_input": "Tenant 1",
                    "expected_status": "success",
                    "description": "User provides valid tenant name",
                    "use_context": True
                }
            ]
        }
    ]

    # Run test scenarios
    for scenario_num, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'#'*70}")
        print(f"# Scenario {scenario_num}: {scenario['name']}")
        print(f"{'#'*70}\n")

        conversation_context = None

        for turn_num, turn in enumerate(scenario['turns'], 1):
            print(f"\n{'─'*70}")
            print(f"Turn {turn_num}: {turn['description']}")
            print(f"{'─'*70}")
            print(f"User: {turn['user_input']}")

            try:
                # Process with context if this is a follow-up
                if turn.get('use_context') and conversation_context:
                    print(f"\n🔗 Using conversation context from previous turn")
                    result = workflow.process_query(
                        turn['user_input'],
                        conversation_context=conversation_context
                    )
                else:
                    result = workflow.process_query(turn['user_input'])

                # Check status
                status = result['status']
                expected = turn['expected_status']

                if status == expected:
                    print(f"\n✓ Status: {status} (expected)")
                else:
                    print(f"\n✗ Status: {status} (expected: {expected})")

                # Display result
                if status == 'needs_clarification':
                    clarification = result['clarification']
                    print(f"\n❓ Clarification:")
                    print(f"  {clarification['clarification_question']}")

                    if clarification.get('suggested_examples'):
                        print(f"\n💡 Suggestions:")
                        for example in clarification['suggested_examples'][:3]:
                            print(f"  • {example}")

                    # Save context for next turn
                    conversation_context = result.get('context')
                    print(f"\n💾 Context saved for next turn")

                elif status == 'success':
                    execution_result = result['result']
                    print(f"\n✓ Success!")

                    if "value" in execution_result:
                        metric = execution_result.get('requested_metric', 'Value')
                        print(f"  {metric.title()}: ${execution_result['value']:,.2f}")

                    if "property_a" in execution_result and "property_b" in execution_result:
                        print(f"  Comparison:")
                        print(f"    {execution_result['property_a']}: ${execution_result['value_a']:,.2f}")
                        print(f"    {execution_result['property_b']}: ${execution_result['value_b']:,.2f}")

                    # Clear context after success
                    conversation_context = None

                elif status == 'error':
                    print(f"\n✗ Error: {result['error']}")
                    conversation_context = None

            except Exception as e:
                print(f"\n✗ Turn failed: {str(e)}")
                logger.exception(f"Error in turn {turn_num}")
                break

        print(f"\n{'#'*70}\n")

    print("="*70)
    print("✓ Conversation Context Testing Completed")
    print("="*70 + "\n")


if __name__ == "__main__":
    test_conversation_context()
