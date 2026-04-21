"""Complete ReAct agent implementation with tool calling."""

import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from sw_agent.core.llm import OllamaClient
from sw_agent.core.messages import Message
from sw_agent.tools.registry import ToolRegistry

import inspect
import os
import sys
from pathlib import Path

# Añadir esta función auxiliar al principio del archivo
def get_caller_info(levels=2):
    """Obtiene información del archivo y función que llama."""
    frame = inspect.currentframe()
    for _ in range(levels):
        if frame is None:
            break
        frame = frame.f_back
    
    if frame:
        filename = frame.f_code.co_filename
        funcname = frame.f_code.co_name
        lineno = frame.f_lineno
        # Obtener solo el nombre del archivo, no la ruta completa
        basename = os.path.basename(filename)
        return f"{basename}:{funcname}:{lineno}"
    return "desconocido"


class ReActStepStatus(Enum):
    """Status of a ReAct step."""
    PENDING = "pending"
    THOUGHT = "thought"
    ACTING = "acting"
    OBSERVING = "observing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class ReActStep:
    """A single step in the ReAct loop."""
    step_number: int
    thought: str = ""
    action: Optional[str] = None
    action_input: Optional[Dict] = None
    observation: Optional[str] = None
    final_answer: Optional[str] = None
    status: ReActStepStatus = ReActStepStatus.PENDING


@dataclass
class ReActResponse:
    """Parsed ReAct response from LLM."""
    final_answer: Optional[str] = None
    action: Optional[str] = None
    action_input: Optional[Dict] = None


class ReActAgent:
    """ReAct (Reasoning + Acting) agent implementation."""
    
    def __init__(
        self,
        llm: OllamaClient,
        tool_registry: ToolRegistry,
        max_steps: int = 10,
        max_retries: int = 3,
        verbose: bool = False
    ):
        self.llm = llm
        self.tool_registry = tool_registry
        self.max_steps = max_steps
        self.max_retries = max_retries
        self.verbose = verbose
        
        self.steps: List[ReActStep] = []
        self.messages: List[Message] = []
        
    async def run(self, user_input: str) -> Tuple[str, List[ReActStep]]:
        """Execute the ReAct loop."""
        import os
        current_dir = os.getcwd()
        
        self.steps = []
        self.messages = [
            Message.system(self._get_system_prompt(current_dir)),
            Message.user(user_input)
        ]
        if self.verbose:
            print("\n" + "=" * 80)
            print(f"🚀 INICIANDO BUCLE REACT")
            print(f"📝 Usuario: {user_input[:100]}")
            print(f"📂 Directorio: {current_dir}")
            print(f"📁 Archivo: {__file__}")
            print("=" * 80 + "\n")
                
        for step_num in range(1, self.max_steps + 1):
            step = ReActStep(step_number=step_num)
            
            if self.verbose:
                print(f"\n{'─' * 80}")
                print(f"🔄 STEP {step_num} de {self.max_steps}")
                print(f"📍 {get_caller_info()}")
                print(f"{'─' * 80}")
            
            try:
                #REASONING PHASE
                if self.verbose:
                    print(f"\n💭 [REASON] Consultando al LLM...")
                    print(f"   📍 {get_caller_info()}")
                
                response = await self._reason(step)
                
                if self.verbose:
                    print(f"   🧠 Thought: {step.thought[:200]}...")
                
                # FINAL ANSWER
                if response.final_answer:
                    step.final_answer = response.final_answer
                    step.status = ReActStepStatus.COMPLETE
                    self.steps.append(step)
                    
                    if self.verbose:
                        print(f"\n✅ [FINAL ANSWER]")
                        print(f"   📍 {get_caller_info()}")
                        print(f"   💬 {response.final_answer[:300]}...")
                        print(f"\n{'=' * 80}")
                        print(f"🏁 BUCLE COMPLETADO en {step_num} pasos")
                        print(f"{'=' * 80}\n")
                            
                    return response.final_answer, self.steps
                
                #ACTION PHASE
                if response.action and response.action_input is not None:
                    step.action = response.action
                    step.action_input = response.action_input
                    step.status = ReActStepStatus.ACTING
                    
                    
                    if self.verbose:
                        print(f"\n🔧 [ACTION] Tool: {response.action}")
                        print(f"   📍 {get_caller_info()}")
                        print(f"   📥 Parámetros: {json.dumps(response.action_input, indent=2, ensure_ascii=False)}")
                        print(f"\n👁️ [OBSERVATION] Ejecutando tool...")
                        print(f"   📍 {get_caller_info()}")
                          
                    observation = await self._act(response.action, response.action_input)
                    
                    step.observation = observation
                    step.status = ReActStepStatus.OBSERVING
                    
                    if self.verbose:
                        preview = observation[:300] + "..." if len(observation) > 300 else observation
                        print(f"   Resultado: {preview}")
                        
                    self._add_reaction_step(step)
                else:
                    error_msg = "No action specified and no final answer provided."
                    step.observation = error_msg
                    step.status = ReActStepStatus.ERROR
                    self._add_reaction_step(step)
                    
                    if self.verbose:
                        print(f"\n⚠️ [ERROR] {error_msg}")
                        print(f"   📍 {get_caller_info()}")
                        
                    
            except Exception as e:
                step.status = ReActStepStatus.ERROR
                step.observation = f"Error in step: {str(e)}"
                self._add_reaction_step(step)
                
                if self.verbose:
                    print(f"\n❌ [EXCEPCIÓN] {str(e)}")
                    print(f"   📍 {get_caller_info()}")
                    import traceback
                    traceback.print_exc()
                
            self.steps.append(step)
            
        error_msg = f"Maximum steps ({self.max_steps}) reached without final answer."
        
        if self.verbose:
            print(f"\n⚠️ [LÍMITE ALCANZADO] {error_msg}")
            print(f"   📍 {get_caller_info()}")
        
        return error_msg, self.steps
        
    async def _reason(self, step: ReActStep) -> ReActResponse:
        """Reasoning phase: LLM generates thought and decides action."""
        
        if self.verbose:
            print(f"   📝 Construyendo prompt para LLM...")
            print(f"      📍 {get_caller_info()}")
        
        messages = []
        
        messages.append({
            "role": "system",
            "content": self._get_react_instruction()
        })
        
        for msg in self.messages:
            messages.append(msg.to_dict())
        
        prompt = self._format_messages_for_prompt(messages)
        
        if self.verbose:
            print(f"   🤖 Enviando a Ollama...")
            print(f"      📍 {get_caller_info()}")
            print(f"      📝 Prompt preview: {prompt[:200]}...")
            
            print("\n" + "=" * 80)
            print("📝 PROMPT ENVIADO AL LLM")
            print("=" * 80)
            print(prompt)
            print("=" * 80)
            print(f"📊 Longitud del prompt: {len(prompt)} caracteres")
            print("=" * 80 + "\n")
            
        response_text = await self.llm.generate(prompt)
        
        if self.verbose:
            print(f"   📨 Respuesta recibida de Ollama")
            print(f"      📍 {get_caller_info()}")
            print(f"      💬 Response preview: {response_text[:200]}...")
            
            print("\n" + "=" * 80)
            print("🤖 RESPUESTA DEL LLM")
            print("=" * 80)
            print(response_text)
            print("=" * 80)
            print(f"📊 Longitud de la respuesta: {len(response_text)} caracteres")
            print("=" * 80 + "\n")
            
        return self._parse_react_response(response_text, step)
    
      
    async def _act(self, action: str, action_input: Dict) -> str:
        """Acting phase: Execute the chosen tool."""
        if self.verbose:
            print(f"   🔍 Buscando tool '{action}' en el registro...")
            print(f"      📍 {get_caller_info()}")
        
        tool = self.tool_registry.get(action)
        
        if not tool:
            available = self.tool_registry.list_tool_names()
            return f"Error: Tool '{action}' not found. Available: {', '.join(available)}"
        
        # Obtener información del módulo de la tool
        tool_module = tool.__class__.__module__
        tool_class = tool.__class__.__name__
        tool_file = sys.modules[tool_module].__file__ if tool_module in sys.modules else "desconocido"
        tool_filename = os.path.basename(tool_file) if tool_file else "desconocido"
            
        if self.verbose:
            print(f"   ✅ Tool encontrada")
            print(f"      📦 Tool class: {tool_class}")
            print(f"      📁 Archivo: {tool_filename}")
            print(f"      📍 {get_caller_info()}")
            print(f"   📞 Ejecutando {action}...")
                
        try:
            result = await tool.execute(**action_input)
            if len(result) > 2000:
                result = result[:2000] + "\n... (truncated)"
                
            if self.verbose:
                print(f"   ✅ Tool ejecutada correctamente")
                print(f"      📍 {get_caller_info()}")
                
            return result
        
        except Exception as e:
            error_msg = f"Error executing {action}: {str(e)}"
            if self.verbose:
                print(f"   ❌ {error_msg}")
                print(f"      📍 {get_caller_info()}")
            return error_msg
        
                
    def _add_reaction_step(self, step: ReActStep) -> None:
        """Add a complete ReAct step to conversation history."""
        thought_msg = Message.thought(step.thought, step.step_number)
        self.messages.append(thought_msg)
        
        if step.action:
            action_content = f"Action: {step.action}\nAction Input: {json.dumps(step.action_input, indent=2)}"
            self.messages.append(Message.assistant(action_content))
        
        if step.observation:
            obs_content = f"Observation: {step.observation}"
            self.messages.append(Message.user(obs_content))
            
    def _get_system_prompt(self, current_dir: str) -> str:
        """Get base system prompt."""
        return f"""You are SW Agent, an AI coding assistant using ReAct.

**IMPORTANT: Your current working directory is: {current_dir}**
When user says "this directory", they mean: {current_dir}

You help with:
- Writing, reviewing, and debugging code
- Reading and editing files
- Running shell commands (with caution)
- Searching for code patterns

Always think step by step and use tools when needed."""
        
    def _get_react_instruction(self) -> str:
        """Get ReAct format instruction."""
        tools_desc = self.tool_registry.get_tools_description()
        
        return f"""You MUST follow this ReAct format EXACTLY:

Available tools:
{tools_desc}

Respond in ONE of these formats:

1. When you need to use a tool:
Thought: [your reasoning]
Action: [tool_name]
Action Input: [JSON with parameters]

2. When you have the final answer:
Thought: [your reasoning]
Final Answer: [your response to the user]

IMPORTANT RULES:
- Always think step by step
- Never make up information - use tools
- Read files before modifying them
- Use Final Answer only when truly done
"""
        
    def _parse_react_response(self, response: str, step: ReActStep) -> ReActResponse:
        """Parse ReAct formatted response."""
        result = ReActResponse()
        
        thought_match = re.search(r'Thought:\s*(.+?)(?=\n(?:Action|Final Answer)|\Z)', response, re.DOTALL)
        if thought_match:
            step.thought = thought_match.group(1).strip()
        else:
            step.thought = "Processing..."
        
        final_match = re.search(r'Final Answer:\s*(.+?)\Z', response, re.DOTALL)
        if final_match:
            result.final_answer = final_match.group(1).strip()
            return result
            
        action_match = re.search(r'Action:\s*(\w+)', response)
        if action_match:
            result.action = action_match.group(1)
            
        input_match = re.search(r'Action Input:\s*(\{.*?\})', response, re.DOTALL)
        if input_match:
            try:
                json_str = input_match.group(1)
                json_str = re.sub(r"'", '"', json_str)
                result.action_input = json.loads(json_str)
            except json.JSONDecodeError:
                result.action_input = {}
                
        return result
        
    def _format_messages_for_prompt(self, messages: List[Dict]) -> str:
        """Format messages into a single prompt string."""
        formatted = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            formatted.append(f"{role.upper()}: {content}")
        return "\n\n".join(formatted)