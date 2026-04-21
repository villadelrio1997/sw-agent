"""Ollama LLM client for ollama Python 0.6.1."""

import logging
from typing import List, Optional

import ollama

from sw_agent.config.settings import Settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for Ollama API - compatible with ollama 0.6.1."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = settings.ollama_model
        self.endpoint = settings.ollama_host
        
        self.client = ollama.Client(host=self.endpoint)
        
    async def generate(self, prompt: str, stream: bool = False) -> str:
        """Generate response from Ollama model."""
        
        if hasattr(self, 'verbose') and self.verbose:
            print(f"      🌐 [OllamaClient.generate]")
            print(f"         📍 {__file__}:generate")
            print(f"         🤖 Modelo: {self.model}")
            print(f"         🔗 Endpoint: {self.endpoint}")
            
            print("\n" + "🔵" * 40)
            print("🌐 [OllamaClient.generate]")
            print(f"   📍 Archivo: {__file__}")
            print(f"   🤖 Modelo: {self.model}")
            print(f"   🔗 Endpoint: {self.endpoint}")
            print(f"   📝 Longitud prompt: {len(prompt)} caracteres")
            print("🔵" * 40)
            
            # Mostrar primeras 10 líneas del prompt (opcional)
            lines = prompt.split('\n')
            print("\n📄 PRIMERAS 10 LÍNEAS DEL PROMPT:")
            for i, line in enumerate(lines[:10]):
                print(f"   {i+1}: {line[:100]}")
            if len(lines) > 10:
                print(f"   ... ({len(lines) - 10} líneas más)")
            print()
                    
        try:
            if stream:
                return await self._stream_generate(prompt)
            else:
                response = self.client.chat(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response["message"]["content"]
        except Exception as e:
            error_msg = f"Error contacting Ollama: {str(e)}"
            if self.verbose:
                print(f"   ❌ {error_msg}")
            return error_msg
                
    async def _stream_generate(self, prompt: str) -> str:
        """Generate response with streaming."""
        try:
            full_response = []
            stream = self.client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
            )
            
            for chunk in stream:
                if "message" in chunk and "content" in chunk["message"]:
                    content = chunk["message"]["content"]
                    full_response.append(content)
                    print(content, end="", flush=True)
                    
            print()
            return "".join(full_response)
        except Exception as e:
            return f"Error in stream: {str(e)}"
            
    async def list_models(self) -> List[str]:
        """List available models in Ollama."""
        try:
            response = self.client.list()
            models = []
            for m in response.models:
                models.append(m.model)
            return models
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
            
    async def test_connection(self) -> bool:
        """Test if Ollama is reachable."""
        try:
            models = await self.list_models()
            return len(models) > 0
        except Exception:
            return False