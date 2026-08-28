import importlib.util
import logging
import sys
from pathlib import Path
from typing import Optional
from app.strategies.base import Strategy

logger = logging.getLogger(__name__)

class DynamicLoader:
    def __init__(self, strategies_dir: str = "app/strategies/dynamic"):
        self.strategies_dir = Path(strategies_dir)
        self.strategies_dir.mkdir(parents=True, exist_ok=True)
        
    def save_and_load(self, code: str, strategy_name: str = "current_strategy") -> Optional[Strategy]:
        file_path = self.strategies_dir / f"{strategy_name}.py"
        
        try:
            with open(file_path, "w") as f:
                f.write(code)
            logger.info(f"Saved dynamic strategy to {file_path}")
            
            # Hot reload
            module_name = f"dynamic_strategy_{strategy_name}"
            spec = importlib.util.spec_from_file_location(module_name, str(file_path))
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                
                # Assume class is named DynamicStrategy
                if hasattr(module, "DynamicStrategy"):
                    return module.DynamicStrategy()
                else:
                    logger.error("DynamicStrategy class not found in generated code.")
                    return None
            else:
                logger.error("Failed to create module spec.")
                return None
                
        except Exception as e:
            logger.error(f"Failed to load dynamic strategy: {e}")
            return None
