"""
Strategy Loader - Dynamically load and manage strategies
"""
import importlib
import inspect
from pathlib import Path
from typing import Dict, List, Optional

from services.scanner.strategies.base_strategy import BaseStrategy
from common.logging_utils import get_logger

logger = get_logger(__name__)


class StrategyLoader:
    """Dynamically load and manage trading strategies"""
    
    def __init__(self):
        self.strategies: Dict[str, BaseStrategy] = {}
        self.load_all_strategies()
    
    def load_all_strategies(self):
        """Auto-discover and load all strategy classes"""
        strategies_dir = Path(__file__).parent / 'strategies'
        
        # Find all Python files in strategies directory
        for file in strategies_dir.glob("*.py"):
            if file.name.startswith("_") or file.name == "base_strategy.py":
                continue
            
            try:
                # Import module
                module_name = f"services.scanner.strategies.{file.stem}"
                module = importlib.import_module(module_name)
                
                # Find all BaseStrategy subclasses
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if issubclass(obj, BaseStrategy) and obj != BaseStrategy:
                        # Instantiate strategy
                        strategy_instance = obj()
                        self.strategies[strategy_instance.name] = strategy_instance
                        logger.info(f"✅ Loaded strategy: {strategy_instance.name}")
            
            except Exception as e:
                logger.error(f"Failed to load strategy from {file}: {e}")
    
    def get_strategy(self, name: str) -> Optional[BaseStrategy]:
        """Get strategy by name"""
        return self.strategies.get(name)
    
    def list_strategies(self) -> List[str]:
        """List all available strategy names"""
        return list(self.strategies.keys())
    
    def reload_strategies(self):
        """Hot-reload all strategies (useful for development)"""
        self.strategies.clear()
        self.load_all_strategies()
        logger.info(f"🔄 Reloaded {len(self.strategies)} strategies")