"""
FastAPI backend for Weather Prediction Agent.

This is the main entry point for the backend API.
"""

import os
import uuid
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
from pathlib import Path

# Setup logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

from backend.agents import WeatherAgent, MessageHistory

# Initialize FastAPI app
app = FastAPI(
    title="Weather Prediction Agent API",
    description="API for weather forecast accuracy prediction using LangGraph and historical pattern matching",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",  # Frontend alternate port
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store active agent sessions (in production, use Redis or similar)
agent_sessions: Dict[str, WeatherAgent] = {}


# Request/Response models
class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str
    session_id: str
    message_count: int
    display_type: Optional[str] = None  # 'current_weather', 'weekly_forecast', or None
    tool_data: Optional[Dict[str, Any]] = None  # Structured data from tools


class HistoryResponse(BaseModel):
    """Response model for history endpoint."""
    session_id: str
    messages: List[Dict[str, Any]]
    count: int


class SessionInfo(BaseModel):
    """Session information model."""
    session_id: str
    user_id: Optional[str]
    message_count: int
    exists: bool


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Weather Prediction Agent API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "chat": "/api/chat",
            "history": "/api/history/{session_id}",
            "clear": "/api/clear/{session_id}",
            "health": "/api/health"
        }
    }


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    # Check if we can connect to MongoDB
    try:
        test_session = f"health_{uuid.uuid4().hex[:8]}"
        with MessageHistory(test_session) as history:
            history.add_message("system", "health check")
            history.clear_history()
        
        mongodb_status = "connected"
    except Exception as e:
        mongodb_status = f"error: {str(e)}"
    
    # Check Gemini API key
    google_api_key = os.getenv("GOOGLE_API_KEY")
    gemini_status = "configured" if google_api_key else "missing"
    
    # Check Chroma
    chroma_api_key = os.getenv("CHROMA_API_KEY")
    chroma_status = "configured" if chroma_api_key else "missing"
    
    return {
        "status": "healthy",
        "services": {
            "mongodb": mongodb_status,
            "gemini": gemini_status,
            "chroma": chroma_status
        },
        "active_sessions": len(agent_sessions)
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with the weather prediction agent.
    
    Creates or reuses an agent session and processes the message.
    """
    try:
        # Generate session ID if not provided
        session_id = request.session_id or f"session_{uuid.uuid4().hex}"
        
        # Get or create agent
        if session_id not in agent_sessions:
            agent_sessions[session_id] = WeatherAgent(
                session_id=session_id,
                user_id=request.user_id
            )
        
        agent = agent_sessions[session_id]
        
        # Process message
        result = agent.invoke(request.message, save_history=True)
        response = result["response"]
        tool_data = result["tool_data"]
        display_type = result.get("display_type")  # Get display_type from agent
        
        # Get message count
        history = agent.get_history()
        
        # Log display_type if present
        if display_type:
            logger.info(f"Using display_type from agent: {display_type}")
        
        # Fallback: Detect display type based on response content if agent didn't provide one
        if not display_type:
            response_lower = response.lower()
            import re
            
            # Primary detection: Count date patterns (most reliable indicator)
            # Look for various date formats:
            # **2025-10-21:**, **October 21, 2025:**, **Tomorrow (Oct 21, 2025):**, **Day 2:**
            # Count ISO dates: **2025-10-21:**
            iso_dates = len(re.findall(r'\*\*\d{4}-\d{2}-\d{2}:', response))
            # Count month name dates: **October 21, 2025:**
            month_dates = len(re.findall(r'\*\*(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}:', response))
            # Count relative dates: **Tomorrow (**, **Day 2 (**, etc.
            relative_dates = len(re.findall(r'\*\*(?:Tomorrow|Day\s+\d+)\s+\(', response))
            
            date_count = iso_dates + month_dates + relative_dates
            has_multiple_dates = date_count >= 3  # 3+ dates = weekly forecast
            
            # Secondary detection: Text patterns (less reliable, used as fallback)
            has_weekly_keywords = any(keyword in response_lower for keyword in [
                "7-day", "seven-day", "weekly", "this week", "the week", "week forecast"
            ])
            
            # Current weather indicators
            has_current_weather = "current weather" in response_lower
            has_temp_and_humidity = "temperature" in response_lower and "humidity" in response_lower
            
            # Decision logic: Prioritize date count over keywords
            if has_multiple_dates:
                display_type = "weekly_forecast"
                logger.info(f"Detected display_type: weekly_forecast (total_dates={date_count}: iso={iso_dates}, month={month_dates}, relative={relative_dates})")
            elif has_weekly_keywords and not has_current_weather:
                # Fallback to keywords if no dates but weekly keywords present
                display_type = "weekly_forecast"
                logger.info(f"Detected display_type: weekly_forecast (keywords=True, total_dates={date_count})")
            elif has_current_weather or has_temp_and_humidity:
                display_type = "current_weather"
                logger.info(f"Detected display_type: current_weather (current_weather={has_current_weather}, temp_humidity={has_temp_and_humidity})")
            else:
                logger.info(f"No display_type detected (plain text, total_dates={date_count})")
        
        logger.info(f"Sending response with display_type={display_type}, has_tool_data={bool(tool_data)}")
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            message_count=len(history),
            display_type=display_type,
            tool_data=tool_data
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@app.get("/api/history/{session_id}", response_model=HistoryResponse)
async def get_history(session_id: str, limit: Optional[int] = None):
    """
    Get conversation history for a session.
    """
    try:
        with MessageHistory(session_id) as history:
            if limit:
                messages = history.get_recent_messages(limit)
            else:
                messages = history.get_messages()
            
            return HistoryResponse(
                session_id=session_id,
                messages=messages,
                count=len(messages)
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"History error: {str(e)}")


@app.get("/api/session/{session_id}", response_model=SessionInfo)
async def get_session_info(session_id: str):
    """
    Get information about a session.
    """
    try:
        with MessageHistory(session_id) as history:
            info = history.get_session_info()
            return SessionInfo(**info)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session info error: {str(e)}")


@app.get("/api/sessions")
async def list_sessions(user_id: Optional[str] = None, limit: int = 20):
    """
    List all chat sessions, optionally filtered by user.
    """
    try:
        from pymongo import MongoClient, DESCENDING
        import os
        
        mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
        database_name = os.getenv("DATABASE_NAME", "weather_prediction")
        
        client = MongoClient(mongodb_url)
        db = client[database_name]
        collection = db['chat_history']
        
        # Build query
        match_query = {}
        if user_id:
            match_query["user_id"] = user_id
        
        # Aggregate sessions
        pipeline = [
            {"$match": match_query} if match_query else {"$match": {}},
            {"$sort": {"created_at": DESCENDING}},
            {"$group": {
                "_id": "$session_id",
                "message_count": {"$sum": 1},
                "first_message": {"$first": "$content"},
                "last_timestamp": {"$max": "$created_at"},
                "location": {"$first": "$metadata.location"}
            }},
            {"$sort": {"last_timestamp": DESCENDING}},
            {"$limit": limit}
        ]
        
        sessions = list(collection.aggregate(pipeline))
        
        # Format response
        result = []
        for session in sessions:
            # Create title from first message
            first_msg = session.get("first_message", "New Chat")
            title = first_msg[:50] + "..." if len(first_msg) > 50 else first_msg
            
            result.append({
                "id": session["_id"],
                "title": title,
                "message_count": session["message_count"],
                "timestamp": session["last_timestamp"].isoformat(),
                "location": session.get("location", "Unknown")
            })
        
        client.close()
        
        return {
            "sessions": result,
            "count": len(result)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"List sessions error: {str(e)}")


@app.delete("/api/clear/{session_id}")
async def clear_history(session_id: str):
    """
    Clear conversation history for a session.
    """
    try:
        # Clear from database
        with MessageHistory(session_id) as history:
            history.clear_history()
        
        # Remove from active sessions
        if session_id in agent_sessions:
            agent_sessions[session_id].close()
            del agent_sessions[session_id]
        
        return {
            "message": "History cleared",
            "session_id": session_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Clear history error: {str(e)}")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    # Close all agent sessions
    for agent in agent_sessions.values():
        agent.close()
    agent_sessions.clear()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

