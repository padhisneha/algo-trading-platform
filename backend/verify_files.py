"""
Verify all required files exist
"""
from pathlib import Path

# Required files
REQUIRED_FILES = [
    # Root
    "requirements.txt",
    ".env.example",
    ".gitignore",
    "README.md",
    
    # Common
    "common/__init__.py",
    "common/config.py",
    "common/firebase_client.py",
    "common/cache.py",
    "common/logging_utils.py",
    
    # Models
    "models/__init__.py",
    "models/market_data.py",
    "models/signals.py",
    "models/trades.py",
    "models/portfolio.py",
    "models/user.py",
    "models/config.py",
    
    # Utils
    "utils/__init__.py",
    "utils/file_lock.py",
    "utils/indicators.py",
    "utils/validators.py",
    "utils/helpers.py",
    "utils/constants.py",
    
    # Services
    "services/__init__.py",
    "services/data_fetcher/__init__.py",
    "services/scanner/__init__.py",
    "services/trader/__init__.py",
    "services/portfolio_manager/__init__.py",
    "services/backtester/__init__.py",
    
    # API
    "api/__init__.py",
    "api/main.py",
    "api/routes/__init__.py",
    
    # Scheduler
    "scheduler/__init__.py",
    "scheduler/app.py",
    "scheduler/jobs.py",
]

def main():
    backend_dir = Path(__file__).parent
    
    print("Verifying file structure...")
    print("=" * 70)
    
    missing_files = []
    empty_files = []
    
    for file_path in REQUIRED_FILES:
        full_path = backend_dir / file_path
        
        if not full_path.exists():
            missing_files.append(file_path)
            print(f"❌ Missing: {file_path}")
        elif full_path.stat().st_size == 0:
            empty_files.append(file_path)
            print(f"⚠️  Empty: {file_path}")
        else:
            print(f"✅ OK: {file_path}")
    
    print("=" * 70)
    
    if missing_files:
        print(f"\n❌ {len(missing_files)} files missing:")
        for f in missing_files:
            print(f"  - {f}")
    
    if empty_files:
        print(f"\n⚠️  {len(empty_files)} files empty:")
        for f in empty_files:
            print(f"  - {f}")
    
    if not missing_files and not empty_files:
        print("\n✅ All required files present and non-empty!")
        return 0
    
    return 1

if __name__ == "__main__":
    exit(main())