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
        elif cmd == "verbose" or cmd.startswith("verbose"):
            await self._toggle_verbose(command)  # Pasar el comando completo
        elif cmd == "new":
            await self._new_conversation()
        elif cmd == "save":
            await self._save_conversation()
        elif cmd == "list":
            await self._list_conversations()
        elif cmd == "status":
            await self._show_status()
        elif cmd.startswith("load"):
            await self._load_conversation(cmd)
        elif cmd.startswith("delete"):
            await self._delete_conversation(cmd)
        elif cmd.startswith("install"):
            await self._install_skill(cmd)
        elif cmd.startswith("skill"):
            await self._run_skill(cmd)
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
[green]/verbose[/green]             - Toggle verbose mode
[green]/save[/green]                - Save current conversation
[green]/load[/green] <id>           - Load a conversation
[green]/list[/green]                - List saved conversations
[green]/delete[/green] <id>         - Delete a conversation
[green]/status[/green]              - Show agent status
[green]/new[/green]                 - Start a new conversation
[green]/clear[/green]               - Clear the screen
[green]/exit[/green]                - Exit the agent

[bold cyan]Skill Management:[/bold cyan]
[green]/install <name>[/green]      - Install a new skill
[green]/skill <name> [args...][/green]  - Run a skill

[bold cyan]Examples:[/bold cyan]
  [dim]>> /skills[/dim]
  [dim]>> /install mi_skill[/dim]
  [dim]>> /skill mi_skill hola mundo[/dim]
  [dim]>> Lista los archivos[/dim]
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
        try:
            skills = await self.agent.skill_manager.list_skills()
            
            if not skills:
                self.console.print("[yellow]No skills installed[/yellow]")
                self.console.print("[dim]Use /install <nombre> to create a skill[/dim]")
                return
                
            table = Table(title="📦 Installed Skills", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Version", style="white")
            table.add_column("Description", style="dim")
            
            for skill in skills:
                table.add_row(skill.name, skill.version, skill.description[:50])
                
            self.console.print(table)
            self.console.print(f"\n[dim]Total: {len(skills)} skills[/dim]")
            
        except Exception as e:
            self.console.print(f"[red]Error loading skills: {e}[/red]")
            
    async def _install_skill(self, cmd: str) -> None:
        """Install a new skill."""
        parts = cmd.split()
        if len(parts) < 2:
            self.console.print("[red]Usage: /install <skill_name>[/red]")
            return
            
        skill_name = parts[1]
        
        self.console.print(f"[yellow]📦 Installing skill '{skill_name}'...[/yellow]")
        
        try:
            success = await self.agent.skill_manager.install_skill(skill_name)
            
            if success:
                self.console.print(f"[green]✅ Skill '{skill_name}' installed successfully![/green]")
                self.console.print(f"[dim]Location: ~/.sw-agent/skills/{skill_name}/[/dim]")
            else:
                self.console.print(f"[red]❌ Failed to install '{skill_name}'[/red]")
        except Exception as e:
            self.console.print(f"[red]❌ Error installing skill: {e}[/red]")
            
    async def _run_skill(self, cmd: str) -> None:
        """Run a skill with arguments."""
        parts = cmd.split()
        if len(parts) < 2:
            self.console.print("[red]Usage: /skill <skill_name> [args...][/red]")
            return
            
        skill_name = parts[1]
        args = parts[2:] if len(parts) > 2 else []
        
        self.console.print(f"[cyan]🎯 Running skill '{skill_name}'...[/cyan]")
        if args:
            self.console.print(f"[dim]Args: {args}[/dim]")
        self.console.print()
        
        with self.console.status(f"[bold green]Executing {skill_name}...[/bold green]"):
            result = await self.agent.skill_manager.run_skill(skill_name, args)
            
        self.console.print()
        self.console.print(Panel(result, title="📤 Result", border_style="green"))
        
    async def _save_conversation(self) -> None:
        """Save current conversation."""
        self.agent.save_current_conversation()
        self.console.print("[green]✅ Conversation saved![/green]")
        self.console.print(f"[dim]ID: {self.agent.current_conversation_id}[/dim]")
        
    async def _list_conversations(self) -> None:
        """List saved conversations."""
        convs = self.agent.list_conversations()
        
        if not convs:
            self.console.print("[yellow]No saved conversations[/yellow]")
            return
            
        table = Table(title="💾 Saved Conversations", style="cyan")
        table.add_column("ID", style="green")
        table.add_column("Messages", style="white")
        table.add_column("Created", style="dim")
        
        for conv in convs:
            short_id = conv["id"][:8] + "..."
            table.add_row(short_id, str(conv["message_count"]), conv["created"][:16] if conv["created"] else "?")
            
        self.console.print(table)
        
    async def _load_conversation(self, cmd: str) -> None:
        """Load a conversation."""
        parts = cmd.split()
        if len(parts) < 2:
            await self._list_conversations()
            self.console.print("\n[dim]Usage: /load <conversation_id>[/dim]")
            return
            
        conv_id = parts[1]
        if self.agent.load_conversation(conv_id):
            self.console.print("[green]✅ Conversation loaded![/green]")
        else:
            self.console.print(f"[red]❌ Conversation '{conv_id}' not found[/red]")
            
    async def _delete_conversation(self, cmd: str) -> None:
        """Delete a conversation."""
        parts = cmd.split()
        if len(parts) < 2:
            self.console.print("[red]Usage: /delete <conversation_id>[/red]")
            return
            
        conv_id = parts[1]
        if self.agent.delete_conversation(conv_id):
            self.console.print(f"[green]✅ Conversation deleted[/green]")
        else:
            self.console.print(f"[red]❌ Conversation '{conv_id}' not found[/red]")
            
    async def _show_status(self) -> None:
        """Show agent status."""
        status = self.agent.get_status()
        
        table = Table(title="📊 Agent Status", style="cyan")
        table.add_column("Property", style="green")
        table.add_column("Value", style="white")
        
        table.add_row("Conversation ID", status["conversation_id"][:16] + "...")
        table.add_row("Model", status["model"])
        table.add_row("Tools", ", ".join(status["tools"]))
        table.add_row("Skills", ", ".join(status["skills"]) if status["skills"] else "None")
        table.add_row("Messages", str(status["messages_count"]))
        
        self.console.print(table)
        
    def _show_model(self) -> None:
        """Show current model info."""
        self.console.print(f"\n[cyan]Current model:[/cyan] {self.agent.llm.model}")
        self.console.print(f"[dim]Ollama endpoint: {self.agent.llm.endpoint}[/dim]")
        
    async def _toggle_verbose(self, cmd: str = "") -> None:
        """Toggle verbose mode with optional level."""
        parts = cmd.split() if cmd else []
        
        if len(parts) > 1 and parts[1] == "llm":
            # Toggle verbose LLM mode
            self.agent.settings.verbose_llm = not getattr(self.agent.settings, 'verbose_llm', False)
            if hasattr(self.agent.react_agent, 'verbose_llm'):
                self.agent.react_agent.verbose_llm = self.agent.settings.verbose_llm
            status = "on" if self.agent.settings.verbose_llm else "off"
            self.console.print(f"[green]Verbose LLM mode: {status}[/green]")
        else:
            # Toggle normal verbose mode
            self.agent.settings.verbose = not self.agent.settings.verbose
            if hasattr(self.agent.react_agent, 'verbose'):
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