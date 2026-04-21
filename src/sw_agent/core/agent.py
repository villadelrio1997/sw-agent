"""Main agent integrating ReAct, tools, storage, and skills."""

import uuid
from typing import List, Optional, Tuple, Dict, Any

from sw_agent.core.llm import OllamaClient
from sw_agent.core.react_agent import ReActAgent, ReActStep
from sw_agent.core.messages import Message
from sw_agent.tools.registry import ToolRegistry
from sw_agent.tools.base import Tool
from sw_agent.skills.manager import SkillManager
from sw_agent.storage import ConversationStore
from sw_agent.config.settings import Settings


class CodingAgent:
    """Main coding agent with ReAct pattern."""
    
    def __init__(self, llm: OllamaClient, settings: Settings):
        self.llm = llm
        self.settings = settings
        
        # Initialize tool registry
        self.tool_registry = ToolRegistry()
        
        # Initialize skill manager
        self.skill_manager = SkillManager(settings)
        
        # Initialize conversation storage
        self.storage = ConversationStore(settings.storage_dir)
        self.current_conversation_id = str(uuid.uuid4())
        
        # Register all tools
        self._register_all_tools()
        
        # Initialize ReAct agent
        self.react_agent = ReActAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_steps=settings.max_react_steps,
            max_retries=settings.max_retries,
            verbose=settings.verbose
        )
        
        self.current_messages: List[Message] = []
        
    def _register_all_tools(self) -> None:
        """Register all tools explicitly."""
        tools_to_register = []
        
        # File operations
        try:
            from sw_agent.tools.file_ops import (
                ReadFileTool, WriteFileTool, EditFileTool,
                AppendFileTool, ListDirectoryTool
            )
            tools_to_register.extend([
                ReadFileTool(),
                WriteFileTool(),
                EditFileTool(),
                AppendFileTool(),
                ListDirectoryTool(),
            ])
        except ImportError as e:
            print(f"  ❌ File tools error: {e}")
            
        # Shell tool
        try:
            from sw_agent.tools.shell import ShellTool
            tools_to_register.append(ShellTool())
        except ImportError as e:
            print(f"  ❌ Shell tool error: {e}")
            
        # Search tools
        try:
            from sw_agent.tools.search import SearchTool, FindFileTool
            tools_to_register.extend([
                SearchTool(),
                FindFileTool(),
            ])
        except ImportError as e:
            print(f"  ❌ Search tools error: {e}")
            
        for tool in tools_to_register:
            try:
                self.tool_registry.register(tool)
            except ValueError:
                pass
                
    async def process_with_react(self, user_input: str) -> Tuple[str, List[ReActStep]]:
        """Process user input using the ReAct pattern."""
        return await self.react_agent.run(user_input)
    
    async def process_simple(self, user_input: str) -> str:
        """Simple processing without ReAct."""
        return await self.llm.generate(user_input)
    
    def new_conversation(self) -> None:
        """Start a new conversation."""
        self.react_agent = ReActAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_steps=self.settings.max_react_steps,
            max_retries=self.settings.max_retries,
            verbose=self.settings.verbose
        )
        self.current_messages = []
        self.current_conversation_id = str(uuid.uuid4())
        
    def save_current_conversation(self) -> None:
        """Save the current conversation."""
        if self.react_agent.messages:
            self.storage.save_conversation(
                self.current_conversation_id,
                self.react_agent.messages
            )
            
    def load_conversation(self, conversation_id: str) -> bool:
        """Load a conversation by ID."""
        messages = self.storage.load_conversation(conversation_id)
        if messages:
            self.react_agent.messages = messages
            self.current_conversation_id = conversation_id
            return True
        return False
        
    def list_conversations(self) -> List[Dict[str, Any]]:
        """List all saved conversations."""
        return self.storage.list_conversations()
        
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        return self.storage.delete_conversation(conversation_id)
        
    async def get_tools(self) -> List[Tool]:
        """Get list of available tools."""
        return self.tool_registry.list_tools()
    
    def update_model(self, model_name: str) -> None:
        """Update the LLM model."""
        self.llm.model = model_name
        self.settings.ollama_model = model_name
        
        self.react_agent = ReActAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_steps=self.settings.max_react_steps,
            max_retries=self.settings.max_retries,
            verbose=self.settings.verbose
        )
    
    async def test_connection(self) -> bool:
        """Test connection to Ollama."""
        return await self.llm.test_connection()
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            "conversation_id": self.current_conversation_id,
            "model": self.llm.model,
            "tools": self.tool_registry.list_tool_names(),
            "skills": self.skill_manager.get_skill_names(),
            "messages_count": len(self.react_agent.messages)
        }