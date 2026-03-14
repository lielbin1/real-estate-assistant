import streamlit as st
import sys
from pathlib import Path
import logging

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from config.llm import get_llm
from graph.orchestrator import create_workflow_orchestrator

# Configure logging
logging.basicConfig(level=logging.WARNING)

# Streamlit app configuration
st.set_page_config(
    page_title="Real Estate Assistant",
    page_icon="🏠",
    layout="wide"
)

# Initialize workflow and state
if "workflow" not in st.session_state:
    llm = get_llm()
    st.session_state.workflow = create_workflow_orchestrator(llm)
    st.session_state.conversation_context = None
    st.session_state.messages = []

# Title and description
st.title("🏠 Real Estate Property Manager Assistant")
st.caption("Ask questions about your properties, get P&L reports, compare properties, and more!")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and "type" in message:
            if message["type"] == "clarification":
                st.warning(message["content"])
                if "suggestions" in message:
                    st.write("**Suggestions:**")
                    for suggestion in message["suggestions"]:
                        st.write(f"• {suggestion}")
            elif message["type"] == "error":
                st.error(message["content"])
            else:
                st.markdown(message["content"])
        else:
            st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask me about your properties..."):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get response from workflow with context
    with st.chat_message("assistant"):
        with st.spinner("Processing your request..."):
            try:
                # Process query through the workflow with conversation context
                result = st.session_state.workflow.process_query(
                    prompt,
                    st.session_state.conversation_context
                )

                # Handle different result statuses
                if result['status'] == 'success':
                    response = result.get('response', '')
                    st.markdown(response)

                    # Save to history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "type": "success"
                    })

                    # Clear context
                    st.session_state.conversation_context = None

                elif result['status'] == 'needs_clarification':
                    # Show clarification question
                    clarification = result['clarification']
                    question = clarification['clarification_question']

                    st.warning(question)

                    if clarification.get('suggested_examples'):
                        st.write("**💡 Suggestions:**")
                        for example in clarification['suggested_examples'][:5]:
                            st.write(f"• {example}")

                    # Save to history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": question,
                        "type": "clarification",
                        "suggestions": clarification.get('suggested_examples', [])
                    })

                    # Save context for next turn
                    st.session_state.conversation_context = result.get('context')

                elif result['status'] == 'unsupported':
                    message = result['message']
                    st.markdown(message)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": message,
                        "type": "success"
                    })
                    st.session_state.conversation_context = None

                elif result['status'] == 'error':
                    error_msg = f"❌ {result['error']}"
                    st.error(error_msg)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "type": "error"
                    })

                    # Clear context on error
                    st.session_state.conversation_context = None

            except Exception as e:
                # Log the full exception
                logging.exception("Error processing query")
                error_msg = f"❌ Sorry, I encountered an error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg,
                    "type": "error"
                })
                st.session_state.conversation_context = None

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")

    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.session_state.conversation_context = None
        st.rerun()

    st.divider()

    st.header("ℹ️ About")
    st.write("""
    This assistant helps you manage your real estate portfolio:

    **What I can do:**
    - Get P&L reports for properties
    - Compare properties
    - Analyze expenses and revenue
    - Show top expense categories
    - Tenant analysis

    **Example queries:**
    - "What's the revenue for Building 17 in 2025?"
    - "Compare Building 17 and Building 180"
    - "Show me the top 5 expense categories"
    - "What's the portfolio P&L for 2025?"
    """)

    st.divider()

    st.header("📊 Available Properties")
    try:
        from tools.data_loader import data_loader
        properties = data_loader.get_unique_properties()
        st.caption(f"Total: {len(properties)} properties")
        with st.expander("View all properties"):
            for prop in properties[:20]:  # Show first 20
                st.text(f"• {prop}")
            if len(properties) > 20:
                st.caption(f"... and {len(properties) - 20} more")
    except:
        st.text("Loading properties...")

    st.divider()
    st.caption("Multi-Agent Real Estate Assistant")
    st.caption("Powered by Claude + Multi-Agent Architecture")
