"""Gestor de Skills para SW Agent."""

import yaml
import importlib.util
import sys
import shutil
from pathlib import Path
from typing import Dict, List, Optional
import logging

from sw_agent.tools.base import Skill
from sw_agent.config.settings import Settings

logger = logging.getLogger(__name__)


class SkillInfo:
    """Información de un skill instalado."""
    
    def __init__(self, name: str, version: str, description: str, path: Path):
        self.name = name
        self.version = version
        self.description = description
        self.path = path
        
    def __repr__(self) -> str:
        return f"SkillInfo(name={self.name}, version={self.version})"


class SkillManager:
    """Gestor de Skills."""
    
    def __init__(self, settings: Settings):
        self.name = "skill_manager"  # Workaround para evitar error de atributo
        self.settings = settings
        self.skills_dir = settings.skills_dir
        
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self._skills: Dict[str, Skill] = {}
        self._load_skills()
        
    def _load_skills(self) -> None:
        """Carga todos los skills del directorio."""
        if not self.skills_dir.exists():
            return
            
        for skill_dir in self.skills_dir.iterdir():
            if not skill_dir.is_dir():
                continue
                
            skill_file = skill_dir / "main.py"
            config_file = skill_dir / "skill.yaml"
            
            if not (skill_file.exists() and config_file.exists()):
                continue
                
            try:
                skill = self._load_skill_from_files(skill_file, config_file)
                if skill:
                    self._skills[skill.name] = skill
                    logger.info(f"Loaded skill: {skill.name}")
            except Exception as e:
                logger.error(f"Failed to load skill {skill_dir.name}: {e}")
                
    def _load_skill_from_files(self, skill_file: Path, config_file: Path) -> Optional[Skill]:
        """Carga un skill desde sus archivos."""
        try:
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading {config_file}: {e}")
            return None
            
        module_name = config.get("name", skill_file.stem)
        spec = importlib.util.spec_from_file_location(module_name, skill_file)
        
        if not spec or not spec.loader:
            logger.error(f"Could not create spec for {skill_file}")
            return None
            
        module = importlib.util.module_from_spec(spec)
        
        try:
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
        except Exception as e:
            logger.error(f"Error executing module {skill_file}: {e}")
            return None
            
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and 
                issubclass(attr, Skill) and 
                attr != Skill):
                try:
                    return attr()
                except Exception as e:
                    logger.error(f"Error instantiating skill {attr_name}: {e}")
                    return None
                    
        return None
        
    async def list_skills(self) -> List[SkillInfo]:
        """Lista todos los skills instalados."""
        result = []
        for skill in self._skills.values():
            result.append(SkillInfo(
                name=skill.name,
                version=skill.version,
                description=skill.description,
                path=self.skills_dir / skill.name
            ))
        return result
        
    async def run_skill(self, name: str, args: List[str]) -> str:
        """Ejecuta un skill por nombre."""
        if name not in self._skills:
            available = ", ".join(self._skills.keys())
            return f"Error: Skill '{name}' not found. Available: {available}"
            
        skill = self._skills[name]
        try:
            return await skill.run(args)
        except Exception as e:
            logger.error(f"Error running skill {name}: {e}")
            return f"Error running skill {name}: {str(e)}"
            
    async def install_skill(self, name: str) -> bool:
        """Instala un nuevo skill con plantilla de ejemplo."""
        if not name.replace('_', '').isalnum():
            logger.error(f"Invalid skill name: {name}")
            return False
            
        skill_dir = self.skills_dir / name
        
        if skill_dir.exists():
            logger.warning(f"Skill {name} already exists at {skill_dir}")
            return False
            
        skill_dir.mkdir(parents=True)
        
        config = {
            "name": name,
            "version": "0.1.0",
            "description": f"Skill '{name}' - funcionalidad personalizada",
            "author": "SW Agent User",
            "tags": ["custom"]
        }
        
        config_file = skill_dir / "skill.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
            
        class_name = ''.join(word.capitalize() for word in name.split('_')) + 'Skill'
        
        template = f'''"""
Skill: {name}
Descripción: {config["description"]}
"""

from typing import List
from sw_agent.tools.base import Skill


class {class_name}(Skill):
    """Implementación del skill {name}."""
    
    @property
    def name(self) -> str:
        return "{name}"
        
    @property
    def version(self) -> str:
        return "0.1.0"
        
    @property
    def description(self) -> str:
        return "{config["description"]}"
        
    async def run(self, args: List[str]) -> str:
        if not args:
            return f"Skill '{self.name}' ejecutado sin argumentos.\\nModifica ~/.sw-agent/skills/{name}/main.py para personalizarlo."
        
        return f"Skill '{self.name}' ejecutado con args: {{args}}\\nModifica ~/.sw-agent/skills/{name}/main.py para personalizarlo."
'''
        
        main_file = skill_dir / "main.py"
        with open(main_file, 'w') as f:
            f.write(template)
            
        self._skills.clear()
        self._load_skills()
        
        logger.info(f"Created skill at {skill_dir}")
        return True
        
    async def uninstall_skill(self, name: str) -> bool:
        """Desinstala un skill."""
        if name not in self._skills:
            return False
            
        skill_dir = self.skills_dir / name
        if skill_dir.exists():
            shutil.rmtree(skill_dir)
            
        del self._skills[name]
        logger.info(f"Uninstalled skill: {name}")
        return True
        
    def get_skill(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)
        
    def get_skill_names(self) -> List[str]:
        return list(self._skills.keys())