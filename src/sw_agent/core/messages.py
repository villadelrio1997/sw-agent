"""Structured message system for the agent conversation."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Literal
import uuid


@dataclass
class ToolCall:
    """Representation of a tool call."""
    id: str
    name: str
    parameters: Dict[str, Any]
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict:
        return {"id": self.id, "name": self.name, "parameters": self.parameters}


@dataclass
class Message:
    """Structured message for agent conversation."""
    role: Literal["system", "user", "assistant", "tool", "thought"]
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    thought: Optional[str] = None
    action: Optional[str] = None
    action_input: Optional[Dict] = None
    observation: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    tool_call_id: Optional[str] = None
    step_number: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        result = {"role": self.role, "content": self.content}
        if self.tool_calls:
            result["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        if self.tool_call_id:
            result["tool_call_id"] = self.tool_call_id
        return result
    
    @classmethod
    def user(cls, content: str) -> "Message":
        return cls(role="user", content=content)
        
    @classmethod
    def assistant(cls, content: str) -> "Message":
        return cls(role="assistant", content=content)
        
    @classmethod
    def system(cls, content: str) -> "Message":
        return cls(role="system", content=content)
        
    @classmethod
    def thought(cls, content: str, step_number: int) -> "Message":
        return cls(role="thought", content=content, thought=content, step_number=step_number)


class Conversation:
    """Container for a sequence of messages."""
    
    def __init__(self, messages: Optional[List[Message]] = None):
        self.messages = messages or []
    
    def add(self, message: Message) -> None:
        self.messages.append(message)
    
    def add_user(self, content: str) -> Message:
        msg = Message.user(content)
        self.messages.append(msg)
        return msg
    
    def add_assistant(self, content: str) -> Message:
        msg = Message.assistant(content)
        self.messages.append(msg)
        return msg
    
    def add_system(self, content: str) -> Message:
        msg = Message.system(content)
        self.messages.append(msg)
        return msg
    
    def get_last_user_message(self) -> Optional[Message]:
        for msg in reversed(self.messages):
            if msg.is_user():
                return msg
        return None
    
    def __len__(self) -> int:
        return len(self.messages)