"""
Centralized logging configuration
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from common.config import get_settings  # Remove 'backend.' prefix


def setup_logging():
    """Setup application-wide logging"""
    settings = get_settings()
    
    # Create logs directory if it doesn't exist
    log_dir = Path(settings.LOGS_DIR)
    log_dir.mkdir(exist_ok=True)
    
    # Log file path
    log_file = log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.log"
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            # Console handler
            logging.StreamHandler(sys.stdout),
            # File handler
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )
    
    # Suppress noisy loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    
    print(f"✅ Logging configured - Level: {settings.LOG_LEVEL}")
    print(f"📝 Log file: {log_file}")


def get_logger(name: str) -> logging.Logger:
    """Get a logger for a specific module"""
    return logging.getLogger(name)