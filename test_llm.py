"""Simple test script to verify LLM configuration"""
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from langchain_core.messages import HumanMessage

print("Testing LLM configuration...")
print(f"Loading model...")

try:
    model = get_llm()
    print(f"✓ Model loaded successfully: {type(model).__name__}")

    print(f"\nTesting API call...")
    response = model.invoke([HumanMessage(content="Hello, please respond with 'OK' if you can hear me.")])
    print(f"✓ API call successful!")
    print(f"Response: {response.content}")

except Exception as e:
    print(f"✗ Error: {type(e).__name__}")
    print(f"Message: {str(e)}")
    import traceback
    traceback.print_exc()
