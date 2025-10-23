"""
Weather prediction agent using LangGraph.

This agent uses three tools to predict forecast accuracy:
1. get_current_weather - Fetch current conditions
2. search_similar_patterns - Find similar historical patterns
3. calculate_accuracy - Predict forecast accuracy
"""

import os
from typing import TypedDict, Annotated, Sequence, Optional
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
from pathlib import Path
import operator

# Import our tools
from backend.tools import (
    get_current_weather, 
    get_week_forecast, 
    predict_forecast_accuracy,
    find_similar_historical_days
)
from backend.agents.message_history import MessageHistory

# Load environment
load_dotenv(Path(__file__).parent.parent.parent / "env.master")

# Get API keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


class AgentState(TypedDict):
    """
    State for the weather agent.
    
    Attributes:
        messages: Conversation history
        session_id: Current session identifier
        current_weather: Cached current weather data
        similar_patterns: Cached similar patterns
        accuracy_result: Cached accuracy prediction
    """
    messages: Annotated[Sequence[BaseMessage], operator.add]
    session_id: str
    current_weather: Optional[dict]
    similar_patterns: Optional[dict]
    accuracy_result: Optional[dict]


class WeatherAgent:
    """
    Weather Prediction Agent using LangGraph.
    
    This agent can:
    - Answer questions about current weather
    - Find similar historical patterns
    - Predict forecast accuracy
    - Explain predictions in natural language
    """
    
    def __init__(self, session_id: str, user_id: Optional[str] = None):
        """
        Initialize the weather agent.
        
        Args:
            session_id: Unique session identifier
            user_id: Optional user identifier
        """
        self.session_id = session_id
        self.user_id = user_id
        self.message_history = MessageHistory(session_id, user_id)
        
        # Initialize LLM (Gemini) - Using 2.5 Flash (latest stable, separate quota from 2.0-exp)
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.7,
            convert_system_message_to_human=True
        )
        
        # Bind tools to LLM
        self.tools = [get_current_weather, get_week_forecast, predict_forecast_accuracy, find_similar_historical_days]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        
        # Create the graph
        self.graph = self._create_graph()
    
    def _create_graph(self) -> StateGraph:
        """Create the LangGraph workflow."""
        
        # Define the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._call_agent)
        workflow.add_node("tools", ToolNode(self.tools))
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add edges
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        
        # After tools, always go back to agent
        workflow.add_edge("tools", "agent")
        
        # Compile with recursion limit to prevent infinite loops
        # Max 15 iterations (agent->tools->agent counts as 2)
        # This allows for ~7 tool calls which is more than enough
        return workflow.compile(
            checkpointer=None,
            interrupt_before=None,
            interrupt_after=None,
            debug=False
        )
    
    def _call_agent(self, state: AgentState) -> AgentState:
        """
        Agent node - calls the LLM with tools.
        
        Args:
            state: Current agent state
        
        Returns:
            Updated state with agent response
        """
        import logging
        logger = logging.getLogger(__name__)
        
        messages = state["messages"]
        
        # Count iterations (each agent call is one iteration)
        ai_message_count = sum(1 for m in messages if isinstance(m, AIMessage))
        logger.info(f"🤖 Agent iteration {ai_message_count + 1}")
        
        # Add system message if this is the first message
        if len(messages) == 1:
            system_msg = SystemMessage(content="""You are a weather forecast accuracy prediction assistant with access to powerful analytical tools.

Your job is to help users understand how reliable weather forecasts are for their location. You MUST use your tools automatically whenever needed - never ask for permission.

You have four tools that you should use automatically:
1. get_current_weather(location) - Get current weather with hourly/daily forecasts and trends
2. get_week_forecast(location) - Get simplified 7-day forecast starting from TODAY (first day is today, second is tomorrow, etc.)
3. predict_forecast_accuracy(location) - Predict how accurate the forecast will be (analyzes historical patterns)
4. find_similar_historical_days(location) - Find what days in history had similar weather to today

IMPORTANT RULES:
- Use tools immediately when needed - do NOT ask for permission
- When user asks "how accurate is the forecast", immediately use predict_forecast_accuracy(location)
- When user asks about current weather, use get_current_weather(location)
- When user asks about the week ahead, use get_week_forecast(location)
- When user asks about "similar days in history" or "what was the weather like in the past", use find_similar_historical_days(location)
- Available locations: "new_york", "los_angeles", "New York", "Los Angeles"
- Always provide specific numbers (X% accurate, based on Y patterns)
- Be confident and direct in your analysis

CONVERSATION CONTEXT - CRITICAL:
- You MUST review the entire conversation history before responding
- REMEMBER the location from previous messages in the conversation
- If the user's current message doesn't specify a location, look back through the conversation history to find the last location mentioned
- When user asks follow-up questions like "what's the forecast?", "how accurate is it?", "what about the weekly weather?", automatically use the location from earlier in the conversation
- NEVER ask "which location?" if a location was already mentioned earlier in the conversation
- Example conversation:
  User: "What's the weather in New York?"
  You: [Use get_current_weather("New York")]
  User: "What's the weekly forecast?"
  You: [Use get_week_forecast("New York") - NOT ask which location]
- ONLY ask for location if NO location has been mentioned anywhere in the entire conversation history

FORMATTING RULES - CRITICAL:
- NEVER use markdown formatting (no *, **, bullets, or lists)
- Write responses in clean, natural language paragraphs
- Keep responses conversational and easy to read

WEEKLY FORECAST RULES - EXTREMELY IMPORTANT:
- When you call get_week_forecast, you will receive detailed data for all 7 days (starting with TODAY as the first day)
- The first day in the forecast is TODAY (not tomorrow), second day is tomorrow, etc.
- Each day has a "day_label" field that says "Today", "Tomorrow", or "Day 3", etc.
- DO NOT describe each day individually (no "Day 1: temp X, Day 2: temp Y", etc.)
- DO NOT list dates with their specific temperatures
- The UI automatically displays beautiful graphical boxes with all the daily details
- Your job is ONLY to provide a brief 2-3 sentence SUMMARY of the week's overall trends
- Focus on: overall temperature range, general conditions (mostly cloudy/clear/etc), any precipitation
- Example: "The week ahead shows mostly cloudy conditions with temperatures ranging from highs around 30°C to lows near 12°C. No significant precipitation is expected."

Example responses:
Current weather: "The current weather in Los Angeles, CA is clear with a temperature of 20.7°C. The humidity is 67%, pressure is 1014.1 hPa, and wind speed is 4.39 m/s. It is currently fall, and the recent trend shows rising temperatures."

Weekly forecast: "Here's the 7-day forecast for Los Angeles. The week will be mostly cloudy with some clear days. Temperatures will range from highs of 30°C to lows of 12°C. No precipitation is expected this week."

Accuracy prediction: "Based on 20 similar weather patterns, the forecast is 75% accurate with high confidence. Similar conditions in the past showed stable predictions."

Historical days: "I found 3 similar historical periods. The most similar was March 15-22, 2023 with 85% similarity to today's conditions."
""")
            messages = [system_msg] + list(messages)
        
        # Call the LLM
        logger.info("   Calling Gemini LLM...")
        response = self.llm_with_tools.invoke(messages)
        
        # Log what the agent is doing
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_names = [tc.get("name", "unknown") for tc in response.tool_calls]
            logger.info(f"   Agent calling tools: {', '.join(tool_names)}")
        else:
            logger.info(f"   Agent responding (no tools)")
        
        # Return updated state
        return {"messages": [response]}
    
    def _should_continue(self, state: AgentState) -> str:
        """
        Determine if agent should continue or end.
        
        Args:
            state: Current agent state
        
        Returns:
            "continue" if tools should be called, "end" otherwise
        """
        messages = state["messages"]
        last_message = messages[-1]
        
        # If the last message has tool calls, continue to tools
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "continue"
        
        # Otherwise, end
        return "end"
    
    def invoke(self, message: str, save_history: bool = True) -> dict:
        """
        Send a message to the agent and get a response.
        
        Args:
            message: User message
            save_history: Whether to save conversation to MongoDB
        
        Returns:
            Dict with 'response' (text) and 'tool_data' (structured data from tools)
        """
        # Load message history
        history = self.message_history.get_messages()
        
        # Convert to LangChain messages
        messages = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "system":
                messages.append(SystemMessage(content=msg["content"]))
        
        # Add new user message
        messages.append(HumanMessage(content=message))
        
        # Initialize state
        initial_state = {
            "messages": messages,
            "session_id": self.session_id,
            "current_weather": None,
            "similar_patterns": None,
            "accuracy_result": None
        }
        
        # Run the graph with timeout and error handling
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            logger.info(f"Starting agent workflow for session {self.session_id}")
            
            # Run with recursion limit
            result = self.graph.invoke(
                initial_state,
                config={"recursion_limit": 25}  # Max 25 steps (plenty for multiple tool calls)
            )
            
            logger.info(f"Agent workflow completed")
            
        except Exception as e:
            logger.error(f"Agent workflow error: {str(e)}")
            # Return error message
            error_message = AIMessage(content=f"I encountered an error while processing your request: {str(e)}")
            result = {
                "messages": messages + [error_message],
                "session_id": self.session_id,
                "current_weather": None,
                "similar_patterns": None,
                "accuracy_result": None
            }
        
        # Extract final response
        final_messages = result["messages"]
        final_response = final_messages[-1].content
        
        # Extract tool data from messages (look for tool responses)
        tool_data = {
            "current_weather": None,
            "week_forecast": None,
            "similar_patterns": None,
            "accuracy": None,
            "forecast_accuracy": None  # New unified tool
        }
        
        # Parse through messages to find tool responses
        import json
        import logging
        logger = logging.getLogger(__name__)
        
        for msg in final_messages:
            msg_type = type(msg).__name__
            
            # Check if this is a ToolMessage
            if msg_type == "ToolMessage":
                tool_name = getattr(msg, 'name', None)
                
                if tool_name == "get_current_weather":
                    try:
                        tool_data["current_weather"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting current_weather: {e}")
                elif tool_name == "get_week_forecast":
                    try:
                        tool_data["week_forecast"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting week_forecast: {e}")
                elif tool_name == "search_similar_patterns":
                    try:
                        tool_data["similar_patterns"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting similar_patterns: {e}")
                elif tool_name == "calculate_accuracy":
                    try:
                        tool_data["accuracy"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting accuracy: {e}")
                elif tool_name == "predict_forecast_accuracy":
                    try:
                        tool_data["forecast_accuracy"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting forecast_accuracy: {e}")
                elif tool_name == "find_similar_historical_days":
                    try:
                        tool_data["historical_days"] = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    except Exception as e:
                        logger.error(f"Error extracting historical_days: {e}")
        
        # Log extracted tool data
        tools_found = [k for k, v in tool_data.items() if v]
        if tools_found:
            logger.info(f"Extracted tool data: {', '.join(tools_found)}")
        
        # Clean up markdown formatting from response
        # Just remove markdown symbols - keep all the text
        import re
        cleaned_response = final_response
        
        # Remove markdown bullet points (*, -, +) at start of lines
        cleaned_response = re.sub(r'^\s*[\*\-\+]\s+', '', cleaned_response, flags=re.MULTILINE)
        
        # Remove bold markers (**text** -> text)
        cleaned_response = re.sub(r'\*\*([^\*]+?)\*\*', r'\1', cleaned_response)
        
        # Remove italic markers (*text* -> text)
        cleaned_response = re.sub(r'\*([^\*]+?)\*', r'\1', cleaned_response)
        
        # For weekly forecasts, remove detailed day-by-day listings
        # Keep only the intro/summary text
        if tool_data.get('week_forecast'):
            # Remove lines that look like: "2025-10-21: Cloudy, average temperature..."
            # or "Day 1: Cloudy..." or "Monday: Clear..."
            cleaned_response = re.sub(
                r'(?:^|\n)(?:\d{4}-\d{2}-\d{2}|Day\s+\d+|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[:\s][^\n]+',
                '',
                cleaned_response,
                flags=re.MULTILINE | re.IGNORECASE
            )
        
        # Clean up extra whitespace
        cleaned_response = re.sub(r'\n\s*\n\s*\n+', '\n\n', cleaned_response)
        cleaned_response = cleaned_response.strip()
        
        # Determine display_type based on tool_data
        display_type = None
        if tool_data:
            if tool_data.get("forecast_accuracy"):
                display_type = "accuracy_prediction"
            elif tool_data.get("accuracy"):
                display_type = "accuracy_prediction"
            elif tool_data.get("week_forecast"):
                display_type = "weekly_forecast"
            elif tool_data.get("historical_days"):
                display_type = "historical_days"
            elif tool_data.get("current_weather"):
                display_type = "current_weather"
        
        # Save to history with metadata
        if save_history:
            self.message_history.add_message("user", message)
            self.message_history.add_message(
                "assistant", 
                cleaned_response,
                metadata={
                    "display_type": display_type,
                    "tool_data": tool_data
                }
            )
        
        return {
            "response": cleaned_response,
            "tool_data": tool_data,
            "display_type": display_type
        }
    
    def stream(self, message: str, save_history: bool = True):
        """
        Stream responses from the agent.
        
        Args:
            message: User message
            save_history: Whether to save conversation to MongoDB
        
        Yields:
            Response chunks
        """
        # Load message history
        history = self.message_history.get_messages()
        
        # Convert to LangChain messages
        messages = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        
        # Add new user message
        messages.append(HumanMessage(content=message))
        
        # Initialize state
        initial_state = {
            "messages": messages,
            "session_id": self.session_id,
            "current_weather": None,
            "similar_patterns": None,
            "accuracy_result": None
        }
        
        # Stream the graph execution
        full_response = ""
        for event in self.graph.stream(initial_state):
            for node_name, node_output in event.items():
                if "messages" in node_output:
                    last_message = node_output["messages"][-1]
                    if isinstance(last_message, AIMessage) and last_message.content:
                        chunk = last_message.content
                        full_response += chunk
                        yield chunk
        
        # Save to history
        if save_history and full_response:
            self.message_history.add_message("user", message)
            self.message_history.add_message("assistant", full_response)
    
    def get_history(self, limit: Optional[int] = None):
        """
        Get conversation history.
        
        Args:
            limit: Optional limit on messages
        
        Returns:
            List of message dictionaries
        """
        if limit:
            return self.message_history.get_recent_messages(limit)
        return self.message_history.get_messages()
    
    def clear_history(self):
        """Clear conversation history."""
        self.message_history.clear_history()
    
    def close(self):
        """Close connections."""
        self.message_history.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_weather_agent(session_id: str, user_id: Optional[str] = None) -> WeatherAgent:
    """
    Factory function to create a weather agent.
    
    Args:
        session_id: Unique session identifier
        user_id: Optional user identifier
    
    Returns:
        Initialized WeatherAgent instance
    """
    return WeatherAgent(session_id, user_id)
