# Prompt Loader Utility
#
# Centralized utility for loading prompt files from the prompts directory

from pathlib import Path


def load_prompt(prompt_name: str) -> str:
    """
    Load prompt from markdown file in the prompts directory.

    Args:
        prompt_name: Name of the prompt file without extension (e.g., "router_prompt")

    Returns:
        str: Contents of the prompt file

    Raises:
        FileNotFoundError: If the prompt file doesn't exist
    """
    prompts_dir = Path(__file__).parent.parent / "prompts"
    prompt_path = prompts_dir / f"{prompt_name}.md"

    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()
