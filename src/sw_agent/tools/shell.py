"""Shell command execution tool with security features."""

import asyncio
import shlex
from pathlib import Path
from typing import List, Set, Optional

from sw_agent.tools.base import Tool


class ShellTool(Tool):
    """Execute shell commands with security restrictions."""
    
    BLOCKED_COMMANDS: Set[str] = {
        "rm", "sudo", "dd", "mkfs", "format", "chmod", "chown",
        "kill", "pkill", "systemctl", "service", "shutdown", "reboot"
    }
    
    @property
    def name(self) -> str:
        return "shell"
        
    @property
    def description(self) -> str:
        return "Execute a shell command (with security restrictions)"
        
    @property
    def parameters(self) -> List[str]:
        return ["command"]
        
    async def execute(self, command: str, **kwargs) -> str:
        # Security check
        command_lower = command.lower()
        for blocked in self.BLOCKED_COMMANDS:
            if f"{blocked} " in command_lower or command_lower.startswith(f"{blocked} "):
                return f"⛔ Security: Command '{blocked}' is blocked"
        
        try:
            args = shlex.split(command)
            process = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=Path.cwd()
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)
            except asyncio.TimeoutError:
                process.kill()
                return "Command timed out after 30 seconds"
                
            output = stdout.decode() if stdout else ""
            error = stderr.decode() if stderr else ""
            
            if process.returncode != 0:
                return f"Command failed (exit {process.returncode}):\n{error or output}"
                
            if len(output) > 5000:
                output = output[:5000] + "\n... (truncated)"
                
            return output or "Command executed successfully (no output)"
        except Exception as e:
            return f"Error executing command: {str(e)}"