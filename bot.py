#!/usr/bin/env python3
"""
LangGraph Tutorial Chatbot with Human-in-the-Loop Capabilities

A sophisticated conversational AI chatbot built with LangGraph that demonstrates
advanced conversation management, tool integration, memory persistence, and 
human-in-the-loop functionality for complex query handling.

Features:
- 🧠 Memory persistence: Maintains conversation context across sessions
- 🔍 Web search integration: Real-time information retrieval via Tavily
- 🤖 Google Gemini 2.0 Flash: Fast, efficient AI responses
- 🔄 State management: Robust conversation flow with conditional routing
- 📝 Interactive CLI: User-friendly command-line interface
- 🛡️ Error handling: Comprehensive error management and graceful exits
- 📊 Real-time streaming: Live response generation and display
- 🤝 Human-in-the-loop: AI can request human assistance for complex queries
- ⏸️ Smart interrupts: Graph execution pauses for human intervention when needed
- 🔄 Seamless resumption: Conversation flow continues naturally after human input

Architecture:
- LangGraph StateGraph for structured conversation flow
- Tool-based architecture with conditional routing
- Memory checkpointer for conversation persistence
- Interrupt-based human assistance integration
- Stream-based real-time response processing

Author: Ebube Imoh
Version: 1.3.0
License: MIT
"""

# ============================================================================
# IMPORTS
# ============================================================================

# Standard library imports
import os
import json
import logging
from typing import Annotated, Dict, List, Any, Union, Optional

# Third-party imports - Core dependencies
from typing_extensions import TypedDict
from dotenv import load_dotenv

# Third-party imports - LangChain ecosystem
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import ToolMessage, BaseMessage, HumanMessage, AIMessage

# Third-party imports - LangGraph framework
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver, InMemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

# Third-party imports - External tools
from langchain_tavily import TavilySearch
from langchain_core.tools import tool, InjectedToolCallId


# ============================================================================
# CONSTANTS AND CONFIGURATION
# ============================================================================

# Model configuration
MODEL_NAME = "google_genai:gemini-2.0-flash"
LLM_MODEL = "gemini-2.0-flash-exp"  # Experimental model for enhanced capabilities

# Search configuration
MAX_SEARCH_RESULTS = 10
MAX_RESULT_CONTENT_LENGTH = 500
TOP_RESULTS_LIMIT = 3

# Application constants
DEFAULT_THREAD_ID = "1"

# User interface messages
WELCOME_MESSAGE = "LangGraph Tutorial Chatbot with Web Search"
CAPABILITY_MESSAGE = "I can search the web to provide you with current information!"
EXIT_INSTRUCTIONS = "Type 'quit', 'exit', or 'q' to end the conversation."
SEPARATOR_LINE = "-" * 60
GOODBYE_MESSAGE = "Goodbye!"
ASSISTANT_PREFIX = "Assistant:"
USER_PREFIX = "User:"

# Exit commands
EXIT_COMMANDS = ["quit", "exit", "q"]

# Environment variable keys
GOOGLE_API_KEY = "GOOGLE_API_KEY"
LANGSMITH_API_KEY = "LANGSMITH_API_KEY"
LANGSMITH_TRACING = "LANGSMITH_TRACING"

# Status messages
LANGSMITH_ENABLED_MSG = "✅ LangSmith tracing enabled for automated monitoring"
LANGSMITH_DISABLED_MSG = "ℹ️  LangSmith tracing disabled (set LANGSMITH_API_KEY and LANGSMITH_TRACING=true to enable)"

# Error messages
GOOGLE_API_KEY_ERROR = (
    "GOOGLE_API_KEY not found in environment variables. "
    "Please create a .env file with your Google API key or set the environment variable. "
    "See .env.example for the template."
)
NO_MESSAGE_ERROR = "No message found in input"
NO_MESSAGES_IN_STATE_ERROR = "No messages found in input state to tool_edge: {}"
GENERIC_ERROR_MSG = "An error occurred: {}"
RETRY_MESSAGE = "Please try again or type 'quit' to exit."
NETWORK_ERROR_MSG = "Network connection error. Please check your internet connection and try again."
INVALID_INPUT_MSG = "Invalid input provided. Please enter a valid message."
GENERAL_ERROR_MSG = "An unexpected error occurred. Please try again."


# ============================================================================
# ENVIRONMENT SETUP AND INITIALIZATION
# ============================================================================

# Load environment variables from .env file
load_dotenv()

# Get Google API key from environment variables
google_api_key = os.getenv(GOOGLE_API_KEY)
if not google_api_key:
    raise ValueError(GOOGLE_API_KEY_ERROR)

# Configure LangSmith tracing for automated monitoring and debugging
langsmith_api_key = os.getenv(LANGSMITH_API_KEY)
langsmith_tracing = os.getenv(LANGSMITH_TRACING, "false").lower() == "true"

if langsmith_api_key and langsmith_tracing:
    os.environ[LANGSMITH_API_KEY] = langsmith_api_key
    os.environ[LANGSMITH_TRACING] = "true"
    print(LANGSMITH_ENABLED_MSG)
else:
    print(LANGSMITH_DISABLED_MSG)


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

# Configure comprehensive logging for error tracking and debugging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('chatbot.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# STATE MANAGEMENT
# ============================================================================

class State(TypedDict):
    """
    State class for managing conversation messages with tool support and custom workflow data.
    
    This class defines the structure of the conversation state that persists throughout
    the chatbot interaction. It uses TypedDict to provide type hints while maintaining
    compatibility with LangGraph's state management system.
    
    The messages field uses the `add_messages` function in the annotation to define
    how this state key should be updated. Instead of overwriting messages, it appends
    new messages to the existing list, maintaining conversation history including
    tool calls and responses.
    
    Custom state keys enable more complex workflows by storing additional context
    information that persists across conversation turns, enabling personalized
    interactions and sophisticated conversation flows.
    
    Attributes:
        messages (Annotated[List[Any], add_messages]): List of conversation messages
            with automatic message appending behavior for maintaining chat history.
            Includes user messages, AI responses, and tool execution results.
        name (str): User's name for personalized interactions and complex workflows.
            Used by the human assistance tool for verification and context.
        birthday (str): User's birthday for personalized interactions and complex workflows.
            Used by the human assistance tool for verification and context.
    
    Example:
        >>> state = State(
        ...     messages=[HumanMessage(content="Hello")],
        ...     name="John",
        ...     birthday="1990-01-01"
        ... )
    """
    messages: Annotated[List[Any], add_messages]
    name: str
    birthday: str


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

@tool
def human_assistance(
    name: str, 
    birthday: str, 
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Request assistance from a human for complex queries or verification tasks.
    
    This tool enables the AI to pause execution and request human intervention
    when dealing with complex queries that require human judgment, verification,
    or additional context. The tool uses LangGraph's interrupt mechanism to
    pause the conversation flow and wait for human input.
    
    The tool presents the current information to the human and asks for verification
    or correction. Based on the human response, it either confirms the information
    or updates it with the corrected values.
    
    Args:
        name (str): The user's name that needs verification or was extracted
            from the conversation context.
        birthday (str): The user's birthday that needs verification or was
            extracted from the conversation context.
        tool_call_id (Annotated[str, InjectedToolCallId]): Automatically injected
            tool call identifier for proper message threading.
    
    Returns:
        Command: A LangGraph Command object containing state updates with
            verified information and a tool message response.
    
    Raises:
        InterruptedError: When the interrupt mechanism is triggered to pause
            execution for human input.
    
    Example:
        >>> # AI calls this tool when it needs human verification
        >>> result = human_assistance("John Doe", "1990-01-01", "tool_123")
        >>> # Execution pauses, human provides input, then continues
    """
    # Interrupt execution to request human input
    human_response = interrupt(
        {
            "question": "Is this correct?",
            "name": name,
            "birthday": birthday,
        },
    )
    
    # Process human response and determine if correction is needed
    if human_response.get("correct", "").lower().startswith("y"):
        # Human confirmed the information is correct
        verified_name = name
        verified_birthday = birthday
        response = "Correct"
    else:
        # Human provided corrections
        verified_name = human_response.get("name", name)
        verified_birthday = human_response.get("birthday", birthday)
        response = f"Made a correction: {human_response}"

    # Create state update with verified information
    state_update = {
        "name": verified_name,
        "birthday": verified_birthday,
        "messages": [ToolMessage(response, tool_call_id=tool_call_id)],
    }
    
    return Command(update=state_update)


# Initialize external tools
tavily_tool: TavilySearch = TavilySearch(
    max_results=MAX_SEARCH_RESULTS,
    description="Search the web for current information and real-time data"
)

# Combine all available tools
tools: List[Any] = [tavily_tool, human_assistance]


# ============================================================================
# LLM INITIALIZATION
# ============================================================================

# Initialize the language model with Google Gemini 2.0 Flash
llm = ChatGoogleGenerativeAI(
    model=LLM_MODEL, 
    api_key=google_api_key,
    temperature=0.7,  # Balanced creativity and consistency
    max_tokens=2048   # Reasonable response length limit
)

# Bind tools to the language model to enable intelligent tool selection
llm_with_tools = llm.bind_tools(tools)


# ============================================================================
# CORE CHATBOT LOGIC
# ============================================================================

def chatbot(state: State) -> Dict[str, List[Any]]:
    """
    Process user messages and generate AI responses using the language model.
    
    This function serves as the core conversation engine, processing user input
    and generating appropriate responses using the configured LLM with tools.
    It handles the main conversation logic and ensures proper tool usage constraints.
    
    The function enforces a constraint of at most one tool call per response to
    maintain conversation flow and prevent excessive tool chaining that could
    lead to confusing or overwhelming interactions.
    
    Args:
        state (State): Current conversation state containing:
            - messages: List of conversation messages including history
            - name: User's name for personalized interactions
            - birthday: User's birthday for context-aware responses
        
    Returns:
        Dict[str, List[Any]]: Updated state containing the new AI response message.
            The response may include tool calls if the AI determines external
            tools are needed to answer the user's query.
        
    Raises:
        Exception: If message processing fails, the error is logged and a
            user-friendly error message is returned instead of crashing.
        
    Example:
        >>> state = State(
        ...     messages=[HumanMessage(content="What's the weather today?")],
        ...     name="Alice",
        ...     birthday="1985-05-15"
        ... )
        >>> result = chatbot(state)
        >>> # Returns: {"messages": [AIMessage with potential tool calls]}
    """
    try:
        # Log the incoming message for debugging and monitoring
        last_message = state['messages'][-1] if state['messages'] else None
        if last_message:
            content_preview = str(last_message.content)[:50] + "..." if len(str(last_message.content)) > 50 else str(last_message.content)
            logger.info(f"Processing message: {content_preview}")
        
        # Generate AI response using the language model with tools
        message = llm_with_tools.invoke(state["messages"])
        
        # Enforce constraint: at most one tool call per response
        # This prevents excessive tool chaining and maintains conversation flow
        assert len(message.tool_calls) <= 1, f"Expected at most 1 tool call, got {len(message.tool_calls)}"
        
        logger.info("Successfully generated AI response")
        return {"messages": [message]}
        
    except Exception as e:
        # Log the error with full traceback for debugging
        error_msg = f"Error in chatbot function: {str(e)}"
        logger.error(error_msg, exc_info=True)
        
        # Return a user-friendly error message instead of crashing
        error_response = AIMessage(
            content="I apologize, but I encountered an error processing your request. Please try again."
        )
        return {"messages": [error_response]}


# ============================================================================
# GRAPH CONSTRUCTION AND ROUTING
# ============================================================================

def route_tools(state: State) -> str:
    """
    Conditional routing function to determine the next step after chatbot response.
    
    This function examines the last AI message to decide the conversation flow
    within the LangGraph state machine. It enables intelligent routing based on
    whether the AI needs to use external tools or is ready to respond directly.
    
    The routing mechanism is crucial for handling complex multi-step conversations
    where tool usage may be required before providing a final answer to the user.
    This creates a flexible conversation flow that can adapt to different query types.
    
    Args:
        state (State): Current conversation state containing the AI's latest response.
            The state can be either a list of messages (legacy format) or a
            dictionary with a 'messages' key (current format).
        
    Returns:
        str: Next node identifier to route to in the conversation graph:
            - "tools": Route to tool execution if AI wants to use external tools
            - END: Route to conversation end if AI is ready to respond directly
    
    Raises:
        ValueError: If no messages are found in the input state, indicating
            an invalid state configuration.
    
    Example:
        >>> # AI response with tool calls (needs web search)
        >>> state = {"messages": [..., ai_message_with_tool_calls]}
        >>> route_tools(state)  # Returns "tools"
        
        >>> # AI response ready for user (direct answer)
        >>> state = {"messages": [..., ai_message_without_tools]}
        >>> route_tools(state)  # Returns END
    """
    # Handle both legacy list format and current dictionary format
    if isinstance(state, list):
        ai_message = state[-1]
    elif messages := state.get("messages", []):
        ai_message = messages[-1]
    else:
        raise ValueError(f"No messages found in input state to tool_edge: {state}")
    
    # Check if the AI message contains tool calls
    if hasattr(ai_message, "tool_calls") and len(ai_message.tool_calls) > 0:
        logger.info(f"Routing to tools: {len(ai_message.tool_calls)} tool call(s) detected")
        return "tools"
    
    logger.info("Routing to END: No tool calls detected")
    return END


# Create and configure the state graph
graph_builder = StateGraph(State)

# Initialize the tool node for handling tool execution
tool_node = ToolNode(tools=tools)

# Add nodes to the graph with clear responsibilities
graph_builder.add_node("chatbot", chatbot)    # Main conversation logic
graph_builder.add_node("tools", tool_node)   # External tool execution

# Define the graph flow and routing logic
graph_builder.add_edge(START, "chatbot")  # Always start with the chatbot

# Conditional routing from chatbot based on tool usage needs
graph_builder.add_conditional_edges(
    "chatbot",
    tools_condition,  # Uses LangGraph's built-in tool condition routing
)

# After tool execution, return to chatbot to process results and respond
graph_builder.add_edge("tools", "chatbot")

# Compile the graph with memory persistence
memory = InMemorySaver()  # In-memory storage for conversation state
graph = graph_builder.compile(checkpointer=memory)

# Configuration for memory persistence with thread identification
config = {"configurable": {"thread_id": DEFAULT_THREAD_ID}}


# ============================================================================
# CONVERSATION HANDLING AND STREAMING
# ============================================================================

def stream_graph_updates(user_input: str) -> None:
    """
    Stream and display real-time updates from the conversation graph.
    
    This function handles the execution of the conversation graph and provides
    real-time streaming of responses to create an interactive chat experience.
    It manages both regular tool execution and human-in-the-loop interrupts.
    
    The function differentiates between different types of tool calls:
    - Human assistance requests: Pauses for user input and interaction
    - Regular tool calls: Executes automatically and continues the conversation
    
    This creates a seamless experience where the AI can both use tools
    autonomously and request human intervention when needed.
    
    Args:
        user_input (str): The user's message to process through the conversation graph.
            This message will be added to the conversation state and processed
            by the chatbot and any necessary tools.
    
    Raises:
        ConnectionError: If network connectivity issues prevent tool execution
            or API calls from completing successfully.
        ValueError: If the user input is invalid or cannot be processed
            by the conversation graph.
        Exception: For any other unexpected errors during graph execution,
            with appropriate error messages displayed to the user.
    
    Example:
        >>> stream_graph_updates("What's the weather in New York?")
        # Streams: AI processes -> calls web search -> displays results
        
        >>> stream_graph_updates("My name is John and I was born in 1990")
        # May trigger human assistance for verification
    """
    try:
        # Create initial state with user message
        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "name": "",      # Will be populated by tools if needed
            "birthday": ""   # Will be populated by tools if needed
        }
        
        # Stream graph execution with real-time updates
        for event in graph.stream(initial_state, config, stream_mode="values"):
            # Get the latest message from the current state
            if "messages" in event and event["messages"]:
                latest_message = event["messages"][-1]
                
                # Handle different types of messages
                if isinstance(latest_message, AIMessage):
                    # Check if this is a tool call or final response
                    if hasattr(latest_message, "tool_calls") and latest_message.tool_calls:
                        tool_call = latest_message.tool_calls[0]
                        
                        # Handle human assistance requests specially
                        if tool_call["name"] == "human_assistance":
                            print(f"\n{ASSISTANT_PREFIX} I need to verify some information with you.")
                            
                            # Extract the information that needs verification
                            args = tool_call.get("args", {})
                            name = args.get("name", "")
                            birthday = args.get("birthday", "")
                            
                            print(f"Name: {name}")
                            print(f"Birthday: {birthday}")
                            
                            # Get human input for verification
                            correct = input("Is this information correct? (y/n): ").strip().lower()
                            
                            if not correct.startswith('y'):
                                # Get corrected information
                                corrected_name = input(f"Please enter the correct name (or press Enter to keep '{name}'): ").strip()
                                corrected_birthday = input(f"Please enter the correct birthday (or press Enter to keep '{birthday}'): ").strip()
                                
                                # Use corrected values if provided
                                if corrected_name:
                                    name = corrected_name
                                if corrected_birthday:
                                    birthday = corrected_birthday
                            
                            # Resume graph execution with human input
                            human_response = {
                                "correct": correct,
                                "name": name,
                                "birthday": birthday
                            }
                            
                            # Continue graph execution with human input
                            for resume_event in graph.stream(
                                Command(resume=human_response), 
                                config, 
                                stream_mode="values"
                            ):
                                if "messages" in resume_event and resume_event["messages"]:
                                    final_message = resume_event["messages"][-1]
                                    if isinstance(final_message, AIMessage) and not hasattr(final_message, "tool_calls"):
                                        print(f"\n{ASSISTANT_PREFIX} {final_message.content}")
                                        break
                        else:
                            # Regular tool call - let it execute automatically
                            print(f"\n{ASSISTANT_PREFIX} Let me search for that information...")
                    else:
                        # Final AI response without tool calls
                        print(f"\n{ASSISTANT_PREFIX} {latest_message.content}")
                        
                elif isinstance(latest_message, ToolMessage):
                    # Tool execution completed - continue to get AI response
                    continue
                    
    except ConnectionError:
        print(f"\n❌ {NETWORK_ERROR_MSG}")
        logger.error("Network connection error during graph execution")
        
    except ValueError as e:
        print(f"\n❌ {INVALID_INPUT_MSG}")
        logger.error(f"Invalid input error: {str(e)}")
        
    except Exception as e:
        print(f"\n❌ {GENERAL_ERROR_MSG}")
        logger.error(f"Unexpected error in stream_graph_updates: {str(e)}", exc_info=True)


def main() -> None:
    """
    Main function to run the interactive chatbot CLI.
    
    This function provides the primary user interface for the chatbot, handling
    the conversation loop, user input processing, and graceful shutdown.
    It creates an interactive command-line experience with clear instructions
    and proper error handling.
    
    The function manages:
    - Welcome message and capability introduction
    - Continuous conversation loop until user exits
    - Input validation and processing
    - Graceful handling of exit commands
    - Error recovery and user guidance
    
    Features:
    - Clear welcome message explaining capabilities
    - Intuitive exit commands (quit, exit, q)
    - Real-time conversation streaming
    - Comprehensive error handling
    - Proper cleanup and shutdown
    
    Raises:
        KeyboardInterrupt: Gracefully handled when user presses Ctrl+C
        EOFError: Gracefully handled when input stream is closed
        Exception: Any other errors are logged and handled gracefully
    
    Example:
        >>> main()
        # Displays welcome message and starts interactive chat
        # User can type messages and receive AI responses
        # Type 'quit' to exit gracefully
    """
    try:
        # Display welcome message and capabilities
        print(f"\n{'='*60}")
        print(f"🤖 {WELCOME_MESSAGE}")
        print(f"{'='*60}")
        print(f"✨ {CAPABILITY_MESSAGE}")
        print(f"💡 {EXIT_INSTRUCTIONS}")
        print(f"{SEPARATOR_LINE}\n")
        
        # Main conversation loop
        while True:
            try:
                # Get user input with clear prompt
                user_input = input(f"{USER_PREFIX} ").strip()
                
                # Handle empty input
                if not user_input:
                    print("Please enter a message or type 'quit' to exit.")
                    continue
                
                # Check for exit commands
                if user_input.lower() in EXIT_COMMANDS:
                    print(f"\n👋 {GOODBYE_MESSAGE}")
                    break
                
                # Process the user's message through the graph
                stream_graph_updates(user_input)
                
            except KeyboardInterrupt:
                # Handle Ctrl+C gracefully
                print(f"\n\n👋 {GOODBYE_MESSAGE}")
                break
                
            except EOFError:
                # Handle end of input stream
                print(f"\n\n👋 {GOODBYE_MESSAGE}")
                break
                
            except Exception as e:
                # Handle any other errors during conversation
                print(f"\n❌ {GENERIC_ERROR_MSG.format(str(e))}")
                print(f"💡 {RETRY_MESSAGE}")
                logger.error(f"Error in main conversation loop: {str(e)}", exc_info=True)
                
    except Exception as e:
        # Handle any errors during initialization
        print(f"\n❌ Failed to start chatbot: {str(e)}")
        logger.error(f"Fatal error in main function: {str(e)}", exc_info=True)


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    """
    Application entry point.
    
    This block ensures the chatbot only runs when the script is executed directly,
    not when imported as a module. It provides a clean separation between
    the chatbot functionality and its execution.
    """
    main()