"""
Helper script to run various commands with proper Python path
"""
import sys
from pathlib import Path

# Add backend to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["api", "test"], help="Command to run")
    args = parser.parse_args()
    
    if args.command == "api":
        from api.main import app
        import uvicorn
        from common.config import get_settings
        
        settings = get_settings()
        uvicorn.run(
            app,
            host=settings.API_HOST,
            port=settings.API_PORT,
            reload=settings.DEBUG
        )
    
    elif args.command == "test":
        import subprocess
        subprocess.run([sys.executable, "test_setup.py"])