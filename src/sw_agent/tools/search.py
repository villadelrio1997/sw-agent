"""Search tool for finding text and patterns in files."""

import re
from pathlib import Path
from typing import List, Tuple

from sw_agent.tools.base import Tool


class SearchTool(Tool):
    """Search for text or patterns in files."""
    
    @property
    def name(self) -> str:
        return "search"
        
    @property
    def description(self) -> str:
        return "Search for text or regex patterns in files"
        
    @property
    def parameters(self) -> List[str]:
        return ["pattern", "path", "file_pattern", "case_sensitive"]
        
    async def execute(
        self,
        pattern: str,
        path: str = ".",
        file_pattern: str = "*",
        case_sensitive: bool = False,
        **kwargs
    ) -> str:
        try:
            search_path = Path(path).expanduser().resolve()
            if not search_path.exists():
                return f"Error: Path '{path}' does not exist"
                
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(re.escape(pattern), flags)
            
            files = []
            if search_path.is_file():
                files.append(search_path)
            else:
                for f in search_path.glob(f"**/{file_pattern}"):
                    if f.is_file() and f.stat().st_size < 1024 * 1024:
                        files.append(f)
                        
            results = []
            for file_path in files[:50]:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        for line_num, line in enumerate(f, 1):
                            if regex.search(line):
                                results.append({
                                    "file": str(file_path),
                                    "line": line_num,
                                    "content": line.strip()[:100]
                                })
                                if len(results) >= 50:
                                    break
                except Exception:
                    continue
                    
            if not results:
                return f"No matches found for '{pattern}'"
                
            output = f"🔍 Found {len(results)} matches for '{pattern}':\n\n"
            for r in results[:20]:
                output += f"  {r['file']}:{r['line']}: {r['content']}\n"
            if len(results) > 20:
                output += f"\n... and {len(results) - 20} more"
                
            return output
        except Exception as e:
            return f"Error searching: {str(e)}"


class FindFileTool(Tool):
    """Find files by name pattern."""
    
    @property
    def name(self) -> str:
        return "find_file"
        
    @property
    def description(self) -> str:
        return "Find files by name pattern"
        
    @property
    def parameters(self) -> List[str]:
        return ["pattern", "path"]
        
    async def execute(self, pattern: str, path: str = ".", **kwargs) -> str:
        try:
            search_path = Path(path).expanduser().resolve()
            if not search_path.exists():
                return f"Error: Path '{path}' does not exist"
                
            matches = []
            for file_path in search_path.glob(f"**/{pattern}"):
                if file_path.is_file():
                    matches.append(file_path)
                    if len(matches) >= 50:
                        break
                        
            if not matches:
                return f"No files found matching '{pattern}'"
                
            output = f"📁 Found {len(matches)} files:\n\n"
            for m in matches[:30]:
                try:
                    rel = m.relative_to(Path.cwd())
                    output += f"  📄 {rel}\n"
                except ValueError:
                    output += f"  📄 {m}\n"
                    
            return output
        except Exception as e:
            return f"Error finding files: {str(e)}"