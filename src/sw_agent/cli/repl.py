"""REPL interface for the SW Agent with ReAct support."""

import asyncio
import os
import uuid
from typing import List

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax

from sw_agent.core.agent import CodingAgent
from sw_agent.core.react_agent import ReActStepStatus
from sw_agent.config.settings import Settings
from sw_agent.cli.commands import CommandHandler


class AgentREPL:
    """REPL for ReAct-based coding agent."""
    
    def __init__(self, agent: CodingAgent, settings: Settings):
        self.agent = agent
        self.settings = settings
        self.console = Console()
        self.current_conversation_id = str(uuid.uuid4())
        
        self.cmd_handler = CommandHandler(agent, self.console)
        
        self.session = PromptSession(
            history=FileHistory(str(settings.history_file)),
            auto_suggest=AutoSuggestFromHistory(),
        )
        
    async def run(self) -> None:
        """Run the main REPL loop."""
        self._print_welcome()
        
        while True:
            try:
                user_input = await self.session.prompt_async(
                    "🤖 sw-agent> ",
                    enable_suspend=True,
                )
                
                if not user_input.strip():
                    continue
                    
                if user_input.startswith("/"):
                    await self.cmd_handler.execute(user_input)
                else:
                    await self._handle_query(user_input)
                    
            except EOFError:
                self.console.print("\n👋 Goodbye!")
                break
            except KeyboardInterrupt:
                continue
                
    def _print_welcome(self) -> None:
        """Print welcome message."""
        current_dir = os.getcwd()
        
        welcome_text = f"""
[bold cyan]SW Agent v{self.settings.version}[/bold cyan]
[dim]ReAct-based AI coding assistant with Ollama[/dim]

[bold]Working Directory:[/bold]
  📁 {current_dir}

[bold]Available Commands:[/bold]
  [green]/help[/green]     - Show this help
  [green]/test[/green]     - Test Ollama connection
  [green]/tools[/green]    - List available tools
  [green]/skills[/green]   - List installed skills
  [green]/model[/green]    - Show current model
  [green]/verbose[/green]  - Toggle verbose mode
  [green]/save[/green]     - Save conversation
  [green]/load[/green]     - Load conversation
  [green]/list[/green]     - List conversations
  [green]/status[/green]   - Show agent status
  [green]/new[/green]      - New conversation
  [green]/clear[/green]    - Clear screen
  [green]/exit[/green]     - Exit agent

[bold]Examples:[/bold]
  [dim]>> Lista los archivos de este directorio[/dim]
  [dim]>> Lee el archivo agent.py[/dim]
  [dim]>> /install mi_skill[/dim]

[dim]Type your coding question to start...[/dim]
"""
        self.console.print(Panel(welcome_text.strip(), border_style="cyan"))
        
    async def _handle_query(self, query: str) -> None:
        """Handle user query with ReAct agent."""
        self.console.print("\n[dim]🔄 Processing...[/dim]\n")
        
        with self.console.status("[bold green]🧠 Reasoning...[/bold green]"):
            final_answer, steps = await self.agent.process_with_react(query)
            
        if self.settings.verbose and steps:
            self._display_react_steps(steps)
            
        self.console.print("\n[bold cyan]✨ Response:[/bold cyan]\n")
        
        code_blocks = self._extract_code_blocks(final_answer)
        if code_blocks:
            for lang, code in code_blocks:
                self.console.print(Syntax(code, lang, theme="monokai"))
                self.console.print()
        else:
            md = Markdown(final_answer)
            self.console.print(md)
            
        self.console.print("\n[dim]" + "─" * 50 + "[/dim]\n")
        
    def _display_react_steps(self, steps: List) -> None:
        """Display ReAct steps."""
        from rich.table import Table
        table = Table(title="ReAct Execution Steps", style="cyan")
        table.add_column("Step", style="yellow")
        table.add_column("Thought", style="dim")
        table.add_column("Action", style="green")
        table.add_column("Status", style="white")
        
        for step in steps:
            status_icon = {
                "complete": "✅",
                "error": "❌",
                "thought": "💭",
                "acting": "🔧",
                "observing": "👁️",
            }.get(step.status.value if hasattr(step.status, 'value') else str(step.status), "⏳")
            
            action_str = step.action if step.action else "-"
            thought_preview = step.thought[:40] + "..." if len(step.thought) > 40 else step.thought
            
            table.add_row(
                str(step.step_number),
                thought_preview,
                action_str,
                f"{status_icon}"
            )
            
        self.console.print(table)
        self.console.print()
        
    def _extract_code_blocks(self, text: str) -> List[tuple]:
        """Extract code blocks from text."""
        import re
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, text, re.DOTALL)
        return [(lang or "text", code.strip()) for lang, code in matches]