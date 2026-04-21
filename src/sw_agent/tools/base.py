"""Base classes for tools and skills."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class Tool(ABC):
    """Base class for agent tools."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name."""
        pass
        
    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description."""
        pass
        
    @property
    @abstractmethod
    def parameters(self) -> List[str]:
        """List of parameter names."""
        pass
        
    @abstractmethod
    async def execute(self, **kwargs) -> str:
        """Execute the tool."""
        pass


class Skill(ABC):
    """Base class for skills."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Skill name."""
        pass
        
    @property
    @abstractmethod
    def version(self) -> str:
        """Skill version."""
        pass
        
    @property
    @abstractmethod
    def description(self) -> str:
        """Skill description."""
        pass
        
    @abstractmethod
    async def run(self, args: List[str]) -> str:
        """Run the skill."""
        pass
        
    async def setup(self) -> None:
        """Optional setup method."""
        pass