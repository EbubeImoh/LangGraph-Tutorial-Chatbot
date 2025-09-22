# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.2] - 2024-01-XX

### Added
- **Comprehensive README.md**: Created detailed project documentation with installation instructions, usage examples, configuration details, and troubleshooting guide
- **Project structure documentation**: Added clear project structure overview and file descriptions
- **API setup guide**: Included step-by-step instructions for obtaining and configuring Google AI and LangSmith API keys
- **Usage examples**: Added practical examples of different conversation types and chatbot capabilities
- **Troubleshooting section**: Comprehensive troubleshooting guide for common issues and error resolution

## [1.3.1] - 2024-01-XX

### Added
- **Comprehensive documentation**: Added extensive docstrings to all functions and classes with detailed parameter descriptions, return values, and examples
- **Enhanced code organization**: Restructured code with clear section headers and logical grouping of imports and constants
- **Improved inline comments**: Added detailed inline comments throughout complex logic sections for better code understanding
- **Professional code structure**: Organized all constants into logical sections with clear categorization
- **Enhanced error handling**: Added comprehensive error messages and logging throughout the application
- **Better type annotations**: Improved type hints and documentation for all function parameters and return values

### Changed
- **Code documentation**: Completely rewrote all docstrings following professional Python documentation standards
- **Constants organization**: Reorganized all constants into logical sections (Model, Search, Application, UI, Environment, Status, Error messages)
- **Function documentation**: Enhanced all function docstrings with comprehensive parameter descriptions, examples, and usage notes
- **Code readability**: Improved code structure with better spacing, comments, and logical flow
- **Error message clarity**: Updated all error messages to be more user-friendly and informative
- **Logging enhancement**: Improved logging configuration with better formatting and file handling

### Technical Details
- Added comprehensive docstrings following Google/NumPy documentation style
- Reorganized imports with clear categorization (Standard library, Third-party core, LangChain ecosystem, LangGraph framework, External tools)
- Enhanced State class documentation with detailed attribute descriptions and examples
- Improved human_assistance tool documentation with comprehensive parameter and return value descriptions
- Added detailed inline comments for complex logic in chatbot, route_tools, and stream_graph_updates functions
- Enhanced main function documentation with complete feature list and error handling details

## [1.3.0] - 2024-01-XX

### Added
- **Custom state keys**: Added `name` and `birthday` fields to the State TypedDict for complex workflow support
- **Enhanced human assistance tool**: Updated `human_assistance` tool to use `InjectedToolCallId` and return `Command` with state updates
- **State-aware workflows**: Enabled more sophisticated conversation flows with persistent user context
- **Advanced tool integration**: Implemented proper tool call handling with state management and verification workflows

### Changed
- **State structure**: Extended State TypedDict to include custom workflow data beyond just messages
- **Tool architecture**: Replaced custom BasicToolNode with standard ToolNode from langgraph.prebuilt
- **Graph routing**: Updated to use tools_condition for more robust conditional routing
- **Memory management**: Switched to InMemorySaver for improved state persistence
- **Chatbot function**: Enhanced to handle new state structure and enforce single tool call constraint

### Technical Details
- Added `InjectedToolCallId` import for advanced tool call handling
- Implemented Command-based state updates in human_assistance tool
- Updated graph compilation to use standard LangGraph prebuilt components
- Enhanced documentation to reflect new state management capabilities
- Improved tool call assertion logic to ensure at most one tool call per response

## [1.2.1] - 2024-01-XX

### Fixed
- **Tool execution display issue**: Fixed bug where AI responses weren't being displayed after tool execution (web search)
- **Interrupt handling**: Improved interrupt handling logic to automatically continue with regular tool execution while preserving human-in-the-loop functionality
- **Stream processing**: Enhanced stream processing to properly handle both human assistance requests and automatic tool execution
- **Response visibility**: Ensured AI responses are properly displayed after web search and other tool operations
- **Exit command error**: Fixed NameError when using exit commands ('quit', 'exit', 'q') by correcting variable name mismatch

### Technical Details
- Modified `stream_graph_updates` function to differentiate between human assistance requests and regular tool calls
- Added automatic continuation for non-human-assistance tool executions
- Improved interrupt handling to prevent hanging on regular tool operations
- Enhanced tool call detection and processing logic
- Fixed `GOODBYE_MSG` variable references to use correct `GOODBYE_MESSAGE` constant

## [1.2.0] - 2024-01-XX

### Added
- **Human-in-the-loop functionality**: Added `human_assistance` tool that allows the AI to request human intervention for complex queries
- **Interactive interrupt handling**: Implemented graph interruption before tool execution to enable human input when needed
- **Enhanced conversation flow**: Updated stream processing to handle human assistance requests seamlessly
- **Smart interrupts**: Graph execution pauses automatically when human assistance is needed
- **Seamless resumption**: Conversation continues naturally after human input is provided
- **Enhanced documentation**: Updated main docstring with comprehensive feature list and architecture overview

### Changed
- **Version bump**: Updated to version 1.2.0 to reflect human-in-the-loop capabilities
- **Enhanced docstring**: Updated main module docstring with new features and architecture details
- **Graph compilation**: Modified to include `interrupt_before=["tools"]` for human-in-the-loop support
- **Stream processing**: Enhanced to handle interrupts and human input seamlessly
- **Tool configuration**: Updated tools list to include both Tavily search and human assistance

### Technical Details
- Added `interrupt` and `Command` imports from `langgraph.types`
- Added `tool` decorator import from `langchain_core.tools`
- Implemented interrupt-based human assistance with proper state management
- Enhanced error handling for human-in-the-loop scenarios

## [Unreleased]

### Added
- LangGraph implementation for structured conversation flow
- Google Gemini 2.0 Flash integration for fast AI responses
- Web search capabilities using Tavily Search API
- Memory persistence for conversation continuity
- Interactive command-line interface with graceful exit commands
- Comprehensive logging system with file and console output
- Detailed error handling with specific exception types
- Type hints throughout the codebase for better code clarity
- Comprehensive docstrings with examples and parameter descriptions
- Constants section for better code maintainability

### Changed
- Reorganized imports with logical grouping and comments
- Improved code structure with clear section headers
- Enhanced error messages with user-friendly formatting
- Updated main function with better error handling and logging
- Improved tool result processing with content length limits
- Enhanced BasicToolNode class with type hints and better documentation
- Modified logging configuration to write only to bot.log file instead of console output
- Filtered console output to show only AI responses, hiding raw Tavily search results
- **Updated TavilySearchResults import to use TavilySearch from langchain-tavily package instead of deprecated langchain-community.tools.tavily_search**

### Fixed
- Missing dependencies in requirements.txt
- Graph compilation issues with proper checkpointer integration
- Tool result formatting for better readability
- Error handling in chatbot function with graceful fallbacks
- Network connectivity error handling in stream processing
- **Resolved TavilySearchResults deprecation warning by migrating to TavilySearch class in langchain-tavily package**

### Security
- Secure API key handling with environment variable validation
- Input validation to prevent empty or malicious inputs
- Proper error logging without exposing sensitive information

## [1.0.0] - 2024-01-XX

### Added
- Initial release of LangGraph Tutorial Chatbot
- Basic chatbot functionality with Google Gemini integration
- Web search capabilities
- Command-line interface
- Environment variable configuration