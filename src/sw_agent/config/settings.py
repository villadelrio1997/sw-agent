"""Configuration management with validation."""

import os
from pathlib import Path
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    """Application settings."""
    
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "codellama:7b"
    max_react_steps: int = 10
    max_retries: int = 3
    verbose: bool = False
    verbose_llm: bool = True  # <-- Nuevo: muestra prompts completos
    version: str = "1.0.0"
    
    config_dir: Path = field(default_factory=lambda: Path.home() / ".sw-agent")
    storage_dir: Path = field(default_factory=lambda: Path.home() / ".sw-agent" / "storage")
    skills_dir: Path = field(default_factory=lambda: Path.home() / ".sw-agent" / "skills")
    history_file: Path = field(default_factory=lambda: Path.home() / ".sw-agent" / "history")
    
    def __post_init__(self):
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        
    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            ollama_model=os.getenv("OLLAMA_MODEL", "codellama:7b"),
            max_react_steps=int(os.getenv("MAX_REACT_STEPS", "10")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            verbose=os.getenv("VERBOSE", "false").lower() == "true",
        )