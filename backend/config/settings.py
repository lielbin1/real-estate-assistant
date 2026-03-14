# Settings and Configuration
#
# Configuration for:
# - LLM settings (model, temperature, etc.)
# - Data paths
# - API keys
# - Agent parameters
# - Workflow settings

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# LLM Provider Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "azure_openai")

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-01-preview")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")

# Ollama Configuration (Free Local LLM alternative)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

# Other Cloud Provider API Keys (optional)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Data Configuration
DATA_PATH = os.getenv("DATA_PATH", "backend/data/")
CORTEX_FILE = os.path.join(DATA_PATH, "cortex.parquet")

# LLM Settings
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))

# Agent Configuration
ROUTER_AGENT_PROMPT_TEMPLATE = """You are a router agent for a real estate property management assistant.
Analyze the user's request and determine:
1. What is the purpose of the request?
2. Is this request supported?
3. Is clarification needed?"""

EXTRACTION_AGENT_PROMPT_TEMPLATE = """Extract the following information from the user's request:
- Addresses
- Timeframe
- Metric (rent, expenses, value, etc.)
- Scope (single property, multiple properties, or all assets)"""

# Workflow Settings
MAX_CLARIFICATION_ROUNDS = 3
ENABLE_VALIDATION = True
