"""Tool registry for managing and discovering tools."""

from typing import Dict, List, Optional, Type, Any
import logging

from sw_agent.tools.base import Tool
from sw_agent.tools.file_ops import ListDirectoryTool

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Central registry for all available tools.
    
    Features:
    - Register/unregister tools
    - List available tools
    - Get tool by name
    - Tool discovery and validation
    """
    
    def __init__(self):
        """Initialize empty tool registry."""
        self._tools: Dict[str, Tool] = {}
        self._register_default_tools()
        
    def _register_default_tools(self) -> None:
        """Register built-in tools."""
        print("DEBUG: Registering default tools in ToolRegistry")
            
        # File operation tools
        try:
            from sw_agent.tools.file_ops import (
                ReadFileTool, WriteFileTool, EditFileTool,
                AppendFileTool, ListDirectoryTool
            )
            from sw_agent.tools.shell import ShellTool
            from sw_agent.tools.search import SearchTool
            file_tools = [
                ReadFileTool(),
                WriteFileTool(),
                EditFileTool(),
                AppendFileTool(),
                ListDirectoryTool(),
            ]
                      
            
            for tool in file_tools:
                self.register(tool)
                
            logger.info(f"Registered {len(file_tools)} file tools")
            
            
        except ImportError as e:
            logger.warning(f"Could not register some default tools: {e}")
            
        # Search tools
        try:
            from sw_agent.tools.search import SearchTool, FindFileTool
            self.register(SearchTool())
            self.register(FindFileTool())
            logger.info("Registered search tools: SearchTool, FindFileTool")
        except ImportError as e:
            logger.warning(f"Search tools not available: {e}")
            
            
    def register(self, tool: Tool) -> None:
        """
        Register a tool in the registry.
        
        Args:
            tool: Tool instance to register
            
        Raises:
            ValueError: If a tool with the same name already exists
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
            
        self._tools[tool.name] = tool
        logger.debug(f"Registered tool: {tool.name}")
        
    def unregister(self, tool_name: str) -> bool:
        """
        Unregister a tool by name.
        
        Args:
            tool_name: Name of the tool to unregister
            
        Returns:
            True if tool was unregistered, False if not found
        """
        if tool_name in self._tools:
            del self._tools[tool_name]
            logger.debug(f"Unregistered tool: {tool_name}")
            return True
        return False
        
    def get(self, tool_name: str) -> Optional[Tool]:
        """
        Get a tool by name.
        
        Args:
            tool_name: Name of the tool to retrieve
            
        Returns:
            Tool instance or None if not found
        """
        return self._tools.get(tool_name)
        
    def list_tools(self) -> List[Tool]:
        """
        List all registered tools.
        
        Returns:
            List of tool instances
        """
        return list(self._tools.values())
        
    def list_tool_names(self) -> List[str]:
        """
        List all registered tool names.
        
        Returns:
            List of tool names
        """
        return list(self._tools.keys())
        
    def get_tools_description(self) -> str:
        """
        Get formatted description of all tools for LLM prompts.
        
        Returns:
            Formatted string with tool descriptions
        """
        if not self._tools:
            return "  No tools available"
            
        lines = []
        for tool in self._tools.values():
            params = ", ".join(tool.parameters)
            lines.append(f"  - {tool.name}({params}): {tool.description}")
        return "\n".join(lines)
        
    def get_tools_schema(self) -> List[Dict]:
        """
        Get tools schema for function calling.
        
        Returns:
            List of tool schemas in OpenAI-compatible format
        """
        schemas = []
        for tool in self._tools.values():
            schema = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": tool.parameters
                    }
                }
            }
            
            # Add parameter properties (simple version)
            for param in tool.parameters:
                schema["function"]["parameters"]["properties"][param] = {
                    "type": "string",
                    "description": f"The {param} parameter"
                }
                
            schemas.append(schema)
            
        return schemas
        
    def has_tool(self, tool_name: str) -> bool:
        """
        Check if a tool exists in the registry.
        
        Args:
            tool_name: Name of the tool to check
            
        Returns:
            True if tool exists
        """
        return tool_name in self._tools
        
    def get_tool_info(self, tool_name: str) -> Optional[Dict]:
        """
        Get detailed information about a specific tool.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            Dictionary with tool info or None if not found
        """
        tool = self.get(tool_name)
        if not tool:
            return None
            
        return {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
            "type": type(tool).__name__
        }
        
    def clear(self) -> None:
        """Clear all tools from registry."""
        self._tools.clear()
        logger.info("Cleared all tools from registry")
        
    def reload_defaults(self) -> None:
        """Reload default tools (clears and re-registers)."""
        self.clear()
        self._register_default_tools()
        
    def __len__(self) -> int:
        """Return number of registered tools."""
        return len(self._tools)
        
    def __contains__(self, tool_name: str) -> bool:
        """Check if tool exists using 'in' operator."""
        return self.has_tool(tool_name)
        
    def __iter__(self):
        """Iterate over tool names."""
        return iter(self._tools.keys())
        
    def __repr__(self) -> str:
        """String representation of the registry."""
        return f"ToolRegistry(tools={list(self._tools.keys())})"