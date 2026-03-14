# Visualize LangGraph
#
# Shows the actual graph structure using LangGraph's visualization

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from graph.workflow import graph


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("LANGGRAPH WORKFLOW VISUALIZATION")
    print("=" * 80 + "\n")

    # Try to display the graph
    try:
        # Get Mermaid diagram (text-based)
        print("Generating Mermaid diagram...\n")
        mermaid = graph.get_graph().draw_mermaid()
        print(mermaid)

        print("\n" + "=" * 80)
        print("Copy the above Mermaid code to https://mermaid.live/ to visualize")
        print("=" * 80 + "\n")

    except Exception as e:
        print(f"Mermaid generation failed: {e}\n")

    # Try PNG visualization (requires graphviz)
    try:
        print("Attempting to generate PNG visualization...")

        png_data = graph.get_graph().draw_mermaid_png()

        output_file = Path("graph_visualization.png")
        with open(output_file, "wb") as f:
            f.write(png_data)

        print(f"✓ Graph saved to: {output_file.absolute()}")
        print("=" * 80 + "\n")

    except ImportError:
        print("PNG generation requires: pip install pygraphviz or pip install graphviz")
        print("=" * 80 + "\n")

    except Exception as e:
        print(f"PNG generation failed: {e}")
        print("=" * 80 + "\n")

    # Print node information
    print("\nGRAPH STRUCTURE:")
    print("-" * 80)

    nodes = graph.get_graph().nodes
    print(f"\nTotal Nodes: {len(nodes)}")

    for node in nodes:
        print(f"  • {node}")

    print("\n" + "=" * 80)