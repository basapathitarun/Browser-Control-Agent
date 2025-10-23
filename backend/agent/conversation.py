
"""
Conversation Manager - Handles conversation state and memory
File: agent/conversation.py
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json


class ConversationManager:
    """
    Manages conversation history and context for a session
    """
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.messages: List[Dict[str, Any]] = []
        self.metadata: Dict[str, Any] = {
            "created_at": datetime.now().isoformat(),
            "user_preferences": {}
        }
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        """Add a message to conversation history"""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        if metadata:
            message["metadata"] = metadata
        
        self.messages.append(message)
    
    def get_messages(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get conversation messages"""
        if limit:
            return self.messages[-limit:]
        return self.messages
    
    def get_context(self, num_messages: int = 5) -> Dict[str, Any]:
        """Get recent conversation context"""
        recent_messages = self.messages[-num_messages:] if num_messages else self.messages
        
        return {
            "session_id": self.session_id,
            "message_count": len(self.messages),
            "recent_messages": recent_messages,
            "user_preferences": self.metadata.get("user_preferences", {})
        }
    
    def get_formatted_history(self, num_messages: int = 10) -> List[Dict[str, str]]:
        """Get formatted message history for LLM"""
        recent = self.messages[-num_messages:] if num_messages else self.messages
        
        formatted = []
        for msg in recent:
            if msg["role"] in ["user", "assistant"]:
                formatted.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        return formatted
    
    def set_preference(self, key: str, value: Any):
        """Set a user preference"""
        self.metadata["user_preferences"][key] = value
    
    def get_preference(self, key: str, default: Any = None) -> Any:
        """Get a user preference"""
        return self.metadata["user_preferences"].get(key, default)
    
    def clear_history(self):
        """Clear conversation history"""
        self.messages = []
    
    def export_history(self) -> str:
        """Export conversation history as JSON"""
        return json.dumps({
            "session_id": self.session_id,
            "metadata": self.metadata,
            "messages": self.messages
        }, indent=2)