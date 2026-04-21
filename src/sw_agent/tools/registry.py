"""Tool registry for managing and discovering tools."""

from typing import Dict, List, Optional
import logging

from sw_agent.tools.base import Tool

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry for all available tools."""
    
    def __init__(self):
        self._tools: Dict[str, Tool] = {}
        
    def register(self, tool: Tool) -> None:
        """Register a tool."""
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' already registered")
        self._tools[tool.name] = tool
        
    def unregister(self, tool_name: str) -> bool:
        """Unregister a tool."""
        if tool_name in self._tools:
            del self._tools[tool_name]
            return True
        return False
        
    def get(self, tool_name: str) -> Optional[Tool]:
        """Get a tool by name."""
        return self._tools.get(tool_name)
        
    def list_tools(self) -> List[Tool]:
        """List all registered tools."""
        return list(self._tools.values())
        
    def list_tool_names(self) -> List[str]:
        """List all registered tool names."""
        return list(self._tools.keys())
        
    def get_tools_description(self) -> str:
        """Get formatted description of all tools."""
        if not self._tools:
            return "  No tools available"
            
        lines = []
        for tool in self._tools.values():
            params = ", ".join(tool.parameters)
            lines.append(f"  - {tool.name}({params}): {tool.description}")
        return "\n".join(lines)
        
    def clear(self) -> None:
        """Clear all tools."""
        self._tools.clear()
        
    def __len__(self) -> int:
        return len(self._tools)
        
    def __contains__(self, tool_name: str) -> bool:
        return tool_name in self._tools