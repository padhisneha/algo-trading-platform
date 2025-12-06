"""
Verify downloaded market data
"""
from pathlib import Path
import json
from collections import defaultdict

from common.config import get_settings

def verify_data():
    """Check all downloaded data files"""
    settings = get_settings()
    data_dir = Path(settings.DATA_DIR)
    
    print("📊 Market Data Summary")
    print("=" * 60)
    
    # Count files by interval
    intervals = defaultdict(list)
    total_records = 0
    
    for interval_dir in data_dir.iterdir():
        if not interval_dir.is_dir():
            continue
        
        for file_path in interval_dir.glob("*.json"):
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    ticker = data['ticker']
                    record_count = data['recordCount']
                    
                    intervals[interval_dir.name].append({
                        'ticker': ticker,
                        'records': record_count
                    })
                    total_records += record_count
            except Exception as e:
                print(f"❌ Error reading {file_path}: {e}")
    
    # Print summary
    for interval, files in sorted(intervals.items()):
        print(f"\n{interval}:")
        print(f"  Files: {len(files)}")
        print(f"  Tickers: {', '.join(f['ticker'] for f in files[:5])}", end='')
        if len(files) > 5:
            print(f" ... and {len(files) - 5} more")
        else:
            print()
        print(f"  Total records: {sum(f['records'] for f in files)}")
    
    print("\n" + "=" * 60)
    print(f"Total files: {sum(len(files) for files in intervals.values())}")
    print(f"Total records: {total_records}")
    print("✅ Data verification complete")

if __name__ == "__main__":
    verify_data()