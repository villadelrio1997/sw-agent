"""File operation tools for reading, writing, and editing files."""

from pathlib import Path
from typing import List

from sw_agent.tools.base import Tool


class ReadFileTool(Tool):
    """Read contents of a file."""
    
    @property
    def name(self) -> str:
        return "read_file"
        
    @property
    def description(self) -> str:
        return "Read the contents of a file"
        
    @property
    def parameters(self) -> List[str]:
        return ["path"]
        
    async def execute(self, path: str, **kwargs) -> str:
        try:
            file_path = Path(path).expanduser().resolve()
            if not file_path.exists():
                return f"Error: File '{path}' not found"
            if not file_path.is_file():
                return f"Error: '{path}' is not a file"
                
            content = file_path.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            result = f"File: {path}\nLines: {len(lines)}\n\n```\n"
            if len(lines) > 200:
                result += "\n".join(lines[:100])
                result += f"\n... (truncated, showing first 100 of {len(lines)} lines)"
            else:
                result += content
            result += "\n```"
            return result
        except Exception as e:
            return f"Error reading file: {str(e)}"


class WriteFileTool(Tool):
    """Write content to a file."""
    
    @property
    def name(self) -> str:
        return "write_file"
        
    @property
    def description(self) -> str:
        return "Write content to a file"
        
    @property
    def parameters(self) -> List[str]:
        return ["path", "content"]
        
    async def execute(self, path: str, content: str, **kwargs) -> str:
        try:
            file_path = Path(path).expanduser().resolve()
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding='utf-8')
            lines = len(content.split('\n'))
            return f"Successfully wrote {len(content)} characters ({lines} lines) to '{path}'"
        except Exception as e:
            return f"Error writing file: {str(e)}"


class EditFileTool(Tool):
    """Edit a file by replacing text."""
    
    @property
    def name(self) -> str:
        return "edit_file"
        
    @property
    def description(self) -> str:
        return "Edit a file by replacing text"
        
    @property
    def parameters(self) -> List[str]:
        return ["path", "old_text", "new_text", "replace_all"]
        
    async def execute(self, path: str, old_text: str, new_text: str, replace_all: bool = False, **kwargs) -> str:
        try:
            file_path = Path(path).expanduser().resolve()
            if not file_path.exists():
                return f"Error: File '{path}' not found"
                
            original = file_path.read_text(encoding='utf-8')
            if old_text not in original:
                return f"Error: Text not found in file"
                
            occurrences = original.count(old_text)
            if replace_all:
                new_content = original.replace(old_text, new_text)
            else:
                new_content = original.replace(old_text, new_text, 1)
                
            file_path.write_text(new_content, encoding='utf-8')
            return f"Successfully edited '{path}': replaced {occurrences if replace_all else 1} occurrence(s)"
        except Exception as e:
            return f"Error editing file: {str(e)}"


class AppendFileTool(Tool):
    """Append content to a file."""
    
    @property
    def name(self) -> str:
        return "append_file"
        
    @property
    def description(self) -> str:
        return "Append content to the end of a file"
        
    @property
    def parameters(self) -> List[str]:
        return ["path", "content"]
        
    async def execute(self, path: str, content: str, **kwargs) -> str:
        try:
            file_path = Path(path).expanduser().resolve()
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'a', encoding='utf-8') as f:
                if file_path.exists() and file_path.stat().st_size > 0:
                    f.write('\n')
                f.write(content)
            return f"Successfully appended to '{path}'"
        except Exception as e:
            return f"Error appending to file: {str(e)}"


class ListDirectoryTool(Tool):
    """List contents of a directory."""
    
    @property
    def name(self) -> str:
        return "list_dir"
        
    @property
    def description(self) -> str:
        return "List files and directories in a path"
        
    @property
    def parameters(self) -> List[str]:
        return ["path"]
        
    async def execute(self, path: str = ".", **kwargs) -> str:
        try:
            dir_path = Path(path).expanduser().resolve()
            if not dir_path.exists():
                return f"Error: Path '{path}' not found"
            if not dir_path.is_dir():
                return f"Error: '{path}' is not a directory"
                
            items = []
            for item in sorted(dir_path.iterdir()):
                if item.is_dir():
                    items.append(f"📁 {item.name}")
                else:
                    size = item.stat().st_size
                    if size < 1024:
                        size_str = f"{size}B"
                    elif size < 1024 * 1024:
                        size_str = f"{size / 1024:.1f}KB"
                    else:
                        size_str = f"{size / (1024*1024):.1f}MB"
                    items.append(f"📄 {item.name:<30} {size_str}")
                    
            if not items:
                return f"Directory '{path}' is empty"
                
            result = f"Directory: {dir_path}\nTotal: {len(items)} items\n\n" + "\n".join(items)
            return result
        except Exception as e:
            return f"Error listing directory: {str(e)}"