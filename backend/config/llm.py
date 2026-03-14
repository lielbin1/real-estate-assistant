# LLM Initialization Helper
#
# Factory function to create LLM instances based on configuration

from config.settings import (
    LLM_PROVIDER,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS,
)


def get_llm():
    """
    Factory function to get the configured LLM instance.

    Returns:
        LLM instance based on LLM_PROVIDER setting
    """
    if LLM_PROVIDER == "azure_openai":
        from langchain_openai import AzureChatOpenAI
        from config.settings import (
            AZURE_OPENAI_ENDPOINT,
            AZURE_OPENAI_API_KEY,
            AZURE_OPENAI_API_VERSION,
            AZURE_OPENAI_DEPLOYMENT,
        )

        return AzureChatOpenAI(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_API_KEY,
            api_version=AZURE_OPENAI_API_VERSION,
            deployment_name=AZURE_OPENAI_DEPLOYMENT,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
    elif LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        from config.settings import OLLAMA_BASE_URL, OLLAMA_MODEL

        return ChatOllama(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
            temperature=LLM_TEMPERATURE,
            num_predict=LLM_MAX_TOKENS,
        )
    elif LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        from config.settings import OPENAI_API_KEY

        return ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model="gpt-4-turbo-preview",
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
    elif LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        from config.settings import ANTHROPIC_API_KEY

        return ChatAnthropic(
            api_key=ANTHROPIC_API_KEY,
            model="claude-3-5-sonnet-20241022",
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {LLM_PROVIDER}")


# Example usage in your agents:
# from backend.config.llm import get_llm
# llm = get_llm()
