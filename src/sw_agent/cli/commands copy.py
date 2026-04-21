"""Command handlers for slash commands."""

import subprocess
import sys
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from sw_agent.core.agent import CodingAgent


class CommandHandler:
    """Handle slash commands like /help, /tools, etc."""
    
    def __init__(self, agent: CodingAgent, console: Console):
        self.agent = agent
        self.console = console
        
    async def execute(self, command: str) -> None:
        """Execute a slash command."""
        cmd = command[1:].strip().lower()
        
        if cmd == "help" or cmd == "h":
            self._show_help()
        elif cmd == "tools":
            await self._list_tools()
        elif cmd == "skills":
            await self._list_skills()
        elif cmd == "model":
            self._show_model()
        elif cmd == "test":
            await self._test_ollama()
        elif cmd == "clear" or cmd == "cls":
            self._clear_screen()
        elif cmd == "exit" or cmd == "quit" or cmd == "q":
            self.console.print("\n👋 Goodbye!")
            sys.exit(0)
        elif cmd == "verbose":
            self._toggle_verbose()
        elif cmd == "new":
            await self._new_conversation()
        else:
            self.console.print(f"[red]Unknown command: {cmd}[/red]")
            self.console.print("[dim]Type /help for available commands[/dim]")
            
    def _show_help(self) -> None:
        """Show help menu."""
        help_text = """
[bold cyan]Available Commands:[/bold cyan]

[green]/help[/green] or [green]/h[/green]     - Show this help message
[green]/test[/green]                - Test Ollama connection
[green]/tools[/green]               - List available tools
[green]/skills[/green]              - List installed skills
[green]/model[/green]               - Show current LLM model
[green]/verbose[/green]             - Toggle verbose mode (show ReAct steps)
[green]/new[/green]                 - Start a new conversation
[green]/clear[/green] or [green]/cls[/green]   - Clear the screen
[green]/exit[/green] or [green]/q[/green]      - Exit the agent

[bold cyan]Examples:[/bold cyan]
  [dim]>> Escribe una función en Python que calcule el factorial[/dim]
  [dim]>> /test[/dim]
  [dim]>> /tools[/dim]
  [dim]>> /verbose[/dim]

[bold cyan]Tips:[/bold cyan]
  • Usa el patrón ReAct automáticamente para tareas complejas
  • El agente puede leer/escribir archivos y ejecutar comandos
  • Las conversaciones se guardan automáticamente
        """
        self.console.print(Panel(help_text, border_style="cyan"))
        
    async def _test_ollama(self) -> None:
        """Test Ollama connection."""
        self.console.print("\n[bold cyan]🔧 Testing Ollama Connection[/bold cyan]\n")
        
        self.console.print(f"[dim]Host:[/dim] {self.agent.llm.endpoint}")
        self.console.print(f"[dim]Model:[/dim] {self.agent.llm.model}")
        self.console.print()
        
        with self.console.status("[bold yellow]Sending test prompt...[/bold yellow]"):
            response = await self.agent.llm.generate("Responde solo con: CONECTADO")
            
        if response and "CONECTADO" in response:
            self.console.print("[green]✅ Connection successful![/green]")
            self.console.print(f"[dim]Response:[/dim] {response}")
        else:
            self.console.print(f"[red]❌ Connection failed: {response}[/red]")
            
    async def _list_tools(self) -> None:
        """List available tools."""
        tools = await self.agent.get_tools()
        
        if not tools:
            self.console.print("[yellow]No tools available[/yellow]")
            return
            
        table = Table(title="🔧 Available Tools", style="cyan")
        table.add_column("Tool", style="green")
        table.add_column("Description", style="white")
        table.add_column("Parameters", style="dim")
        
        for tool in tools:
            params = ", ".join(tool.parameters) if tool.parameters else "none"
            table.add_row(tool.name, tool.description[:60], params)
            
        self.console.print(table)
        
    async def _list_skills(self) -> None:
        """List installed skills."""
        # Por ahora, skills no implementados
        self.console.print("[yellow]Skills system coming soon...[/yellow]")
        
    def _show_model(self) -> None:
        """Show current model info."""
        self.console.print(f"\n[cyan]Current model:[/cyan] {self.agent.llm.model}")
        self.console.print(f"[dim]Ollama endpoint: {self.agent.llm.endpoint}[/dim]")
        
    def _toggle_verbose(self) -> None:
        """Toggle verbose mode."""
        self.agent.settings.verbose = not self.agent.settings.verbose
        self.agent.react_agent.verbose = self.agent.settings.verbose
        status = "on" if self.agent.settings.verbose else "off"
        self.console.print(f"[green]Verbose mode: {status}[/green]")
        
    async def _new_conversation(self) -> None:
        """Start a new conversation."""
        self.agent.new_conversation()
        self.console.print("[green]✨ New conversation started![/green]")
        
    def _clear_screen(self) -> None:
        """Clear terminal screen."""
        subprocess.run(["clear" if sys.platform != "win32" else "cls"], shell=True)