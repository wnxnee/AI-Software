"""
State Manager - Handles conversation memory and slot tracking across turns
Implements Part 1: Sequential Conversation requirements
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json

@dataclass
class ConversationState:
    """Maintains state for a single conversation session"""
    session_id: str
    messages: List[Dict[str, Any]] = field(default_factory=list)
    slots: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    last_intent: Optional[str] = None
    last_action: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def add_message(self, message: Dict[str, Any]):
        """Add a message to conversation history"""
        self.messages.append(message)
        self.updated_at = datetime.now().isoformat()
    
    def get_messages(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get conversation history with optional limit"""
        if limit:
            return self.messages[-limit:]
        return self.messages
    
    def update_slot(self, key: str, value: Any):
        """Update a slot value for tracking entities"""
        self.slots[key] = value
        self.updated_at = datetime.now().isoformat()
    
    def get_slot(self, key: str) -> Optional[Any]:
        """Get a slot value"""
        return self.slots.get(key)
    
    def update_context(self, key: str, value: Any):
        """Update conversation context"""
        self.context[key] = value
        self.updated_at = datetime.now().isoformat()
    
    def get_context(self, key: str) -> Optional[Any]:
        """Get context value"""
        return self.context.get(key)
    
    def set_intent(self, intent: str):
        """Set the last detected intent"""
        self.last_intent = intent
        self.updated_at = datetime.now().isoformat()
    
    def set_action(self, action: str):
        """Set the last executed action"""
        self.last_action = action
        self.updated_at = datetime.now().isoformat()
    
    def clear_slots(self):
        """Clear all slots"""
        self.slots = {}
        self.updated_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary"""
        return {
            "session_id": self.session_id,
            "messages": self.messages,
            "slots": self.slots,
            "context": self.context,
            "last_intent": self.last_intent,
            "last_action": self.last_action,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class ConversationStateManager:
    """
    Manages multiple conversation sessions
    Tracks slots/variables across turns for sequential conversations
    """
    
    def __init__(self):
        self.sessions: Dict[str, ConversationState] = {}
    
    def get_or_create_session(self, session_id: str) -> ConversationState:
        """Get existing session or create new one"""
        if session_id not in self.sessions:
            self.sessions[session_id] = ConversationState(session_id=session_id)
        return self.sessions[session_id]
    
    def get_session(self, session_id: str) -> Optional[ConversationState]:
        """Get existing session"""
        return self.sessions.get(session_id)
    
    def save_session(self, session_id: str, state: ConversationState):
        """Save session state"""
        self.sessions[session_id] = state
    
    def delete_session(self, session_id: str):
        """Delete a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def list_sessions(self) -> List[str]:
        """List all active session IDs"""
        return list(self.sessions.keys())
    
    def export_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Export session to dictionary"""
        state = self.get_session(session_id)
        if state:
            return state.to_dict()
        return None
    
    def import_session(self, session_data: Dict[str, Any]) -> ConversationState:
        """Import session from dictionary"""
        session_id = session_data["session_id"]
        state = ConversationState(
            session_id=session_id,
            messages=session_data.get("messages", []),
            slots=session_data.get("slots", {}),
            context=session_data.get("context", {}),
            last_intent=session_data.get("last_intent"),
            last_action=session_data.get("last_action"),
            created_at=session_data.get("created_at", datetime.now().isoformat()),
            updated_at=session_data.get("updated_at", datetime.now().isoformat())
        )
        self.sessions[session_id] = state
        return state


class SlotExtractor:
    """
    Helper class to extract and track entities/slots from user input
    Used for maintaining context across turns
    """
    
    @staticmethod
    def extract_location(text: str) -> Optional[str]:
        """Extract location mentions from text"""
        text_lower = text.lower()
        
        # Common location patterns
        locations = [
            "petaling jaya", "pj", "ss 2", "ss2", "kuala lumpur", "kl",
            "subang", "damansara", "cheras", "ampang", "bangsar",
            "mid valley", "pavilion", "klcc", "sunway", "mont kiara"
        ]
        
        for location in locations:
            if location in text_lower:
                return location
        
        return None
    
    @staticmethod
    def extract_time_query(text: str) -> bool:
        """Check if text is asking about time/opening hours"""
        time_keywords = [
            "opening time", "open", "close", "hours", "operating hours",
            "what time", "when", "schedule"
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in time_keywords)
    
    @staticmethod
    def extract_outlet_query(text: str) -> bool:
        """Check if text is asking about outlets"""
        outlet_keywords = [
            "outlet", "store", "branch", "location", "address", "where"
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in outlet_keywords)
    
    @staticmethod
    def extract_product_query(text: str) -> bool:
        """Check if text is asking about products"""
        product_keywords = [
            "product", "tumbler", "bottle", "mug", "cup", "drinkware",
            "buy", "purchase", "price", "sell"
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in product_keywords)
    
    @staticmethod
    def extract_calculation_query(text: str) -> bool:
        """Check if text contains arithmetic intent"""
        calc_keywords = [
            "calculate", "compute", "add", "subtract", "multiply", "divide",
            "plus", "minus", "times", "divided by", "+", "-", "*", "/"
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in calc_keywords)
