"""
Message history management with MongoDB storage.

This module provides functionality to save and retrieve conversation history
from MongoDB, enabling persistent chat sessions.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from pymongo import MongoClient, ASCENDING
from dotenv import load_dotenv
from pathlib import Path

# Load environment
load_dotenv(Path(__file__).parent.parent.parent / "env.master")

# MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")


class MessageHistory:
    """
    Manages conversation history storage in MongoDB.
    
    Each conversation has:
    - session_id: Unique identifier for the conversation
    - messages: List of messages (role + content)
    - metadata: User info, timestamps, etc.
    """
    
    def __init__(self, session_id: str, user_id: Optional[str] = None):
        """
        Initialize message history manager.
        
        Args:
            session_id: Unique session identifier
            user_id: Optional user identifier
        """
        self.session_id = session_id
        self.user_id = user_id
        self.client = MongoClient(MONGODB_URL)
        self.db = self.client[DATABASE_NAME]
        self.collection = self.db['chat_history']
        self._ensure_indexes()
    
    def _ensure_indexes(self):
        """Create indexes for efficient queries."""
        # Index on session_id for fast lookups
        self.collection.create_index([("session_id", ASCENDING)])
        
        # Index on user_id for user-specific queries
        self.collection.create_index([("user_id", ASCENDING)])
        
        # Index on timestamp for chronological queries
        self.collection.create_index([("created_at", ASCENDING)])
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Add a message to the conversation history.
        
        Args:
            role: Message role ("user", "assistant", "system")
            content: Message content
            metadata: Optional metadata (tool calls, etc.)
        """
        message_doc = {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "created_at": datetime.now(),
            "timestamp": datetime.now().isoformat()
        }
        
        self.collection.insert_one(message_doc)
    
    def add_messages(self, messages: List[Dict[str, str]]):
        """
        Add multiple messages at once.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
        """
        for message in messages:
            self.add_message(
                role=message.get("role", "user"),
                content=message.get("content", ""),
                metadata=message.get("metadata")
            )
    
    def get_messages(self, limit: Optional[int] = None) -> List[Dict[str, str]]:
        """
        Retrieve messages for this session.
        
        Args:
            limit: Optional limit on number of messages to retrieve
        
        Returns:
            List of message dictionaries
        """
        query = {"session_id": self.session_id}
        
        cursor = self.collection.find(query).sort("created_at", ASCENDING)
        
        if limit:
            cursor = cursor.limit(limit)
        
        messages = []
        for doc in cursor:
            messages.append({
                "role": doc["role"],
                "content": doc["content"],
                "timestamp": doc["timestamp"],
                "metadata": doc.get("metadata", {})
            })
        
        return messages
    
    def get_recent_messages(self, n: int = 10) -> List[Dict[str, str]]:
        """
        Get the N most recent messages.
        
        Args:
            n: Number of recent messages to retrieve
        
        Returns:
            List of recent message dictionaries
        """
        query = {"session_id": self.session_id}
        
        cursor = self.collection.find(query).sort("created_at", -1).limit(n)
        
        messages = list(cursor)
        messages.reverse()  # Return in chronological order
        
        return [
            {
                "role": doc["role"],
                "content": doc["content"],
                "timestamp": doc["timestamp"],
                "metadata": doc.get("metadata", {})
            }
            for doc in messages
        ]
    
    def clear_history(self):
        """Clear all messages for this session."""
        self.collection.delete_many({"session_id": self.session_id})
    
    def get_session_info(self) -> Dict[str, Any]:
        """
        Get information about the current session.
        
        Returns:
            Dictionary with session metadata
        """
        messages = self.get_messages()
        
        if not messages:
            return {
                "session_id": self.session_id,
                "user_id": self.user_id,
                "message_count": 0,
                "exists": False
            }
        
        first_message = messages[0]
        last_message = messages[-1]
        
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "message_count": len(messages),
            "first_message_at": first_message["timestamp"],
            "last_message_at": last_message["timestamp"],
            "exists": True
        }
    
    def close(self):
        """Close MongoDB connection."""
        self.client.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def list_user_sessions(user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    List all sessions for a user.
    
    Args:
        user_id: User identifier
        limit: Maximum number of sessions to return
    
    Returns:
        List of session information dictionaries
    """
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    collection = db['chat_history']
    
    # Get unique session IDs for this user
    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {
            "_id": "$session_id",
            "message_count": {"$sum": 1},
            "first_message": {"$min": "$created_at"},
            "last_message": {"$max": "$created_at"}
        }},
        {"$sort": {"last_message": -1}},
        {"$limit": limit}
    ]
    
    sessions = []
    for doc in collection.aggregate(pipeline):
        sessions.append({
            "session_id": doc["_id"],
            "message_count": doc["message_count"],
            "first_message_at": doc["first_message"].isoformat(),
            "last_message_at": doc["last_message"].isoformat()
        })
    
    client.close()
    return sessions


def delete_session(session_id: str) -> int:
    """
    Delete an entire session.
    
    Args:
        session_id: Session to delete
    
    Returns:
        Number of messages deleted
    """
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    collection = db['chat_history']
    
    result = collection.delete_many({"session_id": session_id})
    
    client.close()
    return result.deleted_count

