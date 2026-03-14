# Print Graph Structure
#
# Visualizes the LangGraph workflow

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from graph.workflow import print_graph

if __name__ == "__main__":
    print_graph()
