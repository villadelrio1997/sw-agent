"""Skill: code_review - Revisión de código automática."""

from typing import List
from sw_agent.tools.base import Skill


class CodeReviewSkill(Skill):
    """Skill para revisar código y sugerir mejoras."""
    
    @property
    def name(self) -> str:
        return "code_review"
        
    @property
    def version(self) -> str:
        return "1.0.0"
        
    @property
    def description(self) -> str:
        return "Revisa un archivo de código y sugiere mejoras"
        
    async def run(self, args: List[str]) -> str:
        if not args:
            return "❌ Uso: /skill code_review <ruta_del_archivo>"
            
        file_path = args[0]
        
        return f"""
🔍 **Code Review: {file_path}**

Este skill es una plantilla. Para implementarlo:

1. Usa la tool `read_file` para leer el archivo
2. Usa la tool `search` para buscar patrones
3. Analiza el código con el LLM

**Tareas típicas:**
- ✅ Verificar estilo de código
- ✅ Detectar posibles bugs
- ✅ Sugerir mejoras de rendimiento
- ✅ Identificar código duplicado
"""