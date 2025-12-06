"""
Thread-safe file manager for market data
Cross-platform compatible (Windows & Unix)
"""
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import threading

from common.config import get_settings
from common.logging_utils import get_logger
from models.market_data import MarketDataResponse, CandleData

logger = get_logger(__name__)

# Platform detection
IS_WINDOWS = sys.platform == 'win32'

if IS_WINDOWS:
    try:
        import msvcrt
        WINDOWS_LOCKING_AVAILABLE = True
    except ImportError:
        WINDOWS_LOCKING_AVAILABLE = False
        logger.warning("msvcrt not available, file locking disabled on Windows")
else:
    try:
        import fcntl
        UNIX_LOCKING_AVAILABLE = True
    except ImportError:
        UNIX_LOCKING_AVAILABLE = False
        logger.warning("fcntl not available, file locking disabled on Unix")


class FileLock:
    """Cross-platform file locking with improved error handling"""
    
    def __init__(self, file_handle, shared: bool = False):
        self.file_handle = file_handle
        self.shared = shared
        self.locked = False
    
    def acquire(self):
        """Acquire lock (best effort, won't fail on errors)"""
        if self.locked:
            return
        
        try:
            if IS_WINDOWS and WINDOWS_LOCKING_AVAILABLE:
                # Windows locking - lock first byte only
                self.file_handle.seek(0)
                msvcrt.locking(
                    self.file_handle.fileno(),
                    msvcrt.LK_NBLCK if self.shared else msvcrt.LK_NBLCK,
                    1
                )
                self.locked = True
            elif not IS_WINDOWS and UNIX_LOCKING_AVAILABLE:
                # Unix locking
                lock_type = fcntl.LOCK_SH if self.shared else fcntl.LOCK_EX
                fcntl.flock(self.file_handle.fileno(), lock_type | fcntl.LOCK_NB)
                self.locked = True
        except (IOError, OSError):
            # Lock acquisition failed - continue without lock
            # This is fine for single-process scenarios
            pass
    
    def release(self):
        """Release lock (best effort, won't fail on errors)"""
        if not self.locked:
            return
        
        try:
            if IS_WINDOWS and WINDOWS_LOCKING_AVAILABLE:
                self.file_handle.seek(0)
                msvcrt.locking(self.file_handle.fileno(), msvcrt.LK_UNLCK, 1)
                self.locked = False
            elif not IS_WINDOWS and UNIX_LOCKING_AVAILABLE:
                fcntl.flock(self.file_handle.fileno(), fcntl.LOCK_UN)
                self.locked = False
        except (IOError, OSError):
            # Unlock failed - file might be closed already
            pass
    
    def __enter__(self):
        self.acquire()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()


class DataFileManager:
    """Manages local file storage for market data with thread-safe operations"""
    
    def __init__(self):
        settings = get_settings()
        self.base_path = Path(settings.DATA_DIR)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Thread lock for extra safety in single-process scenarios
        self._thread_lock = threading.Lock()
    
    def _get_file_path(self, ticker: str, interval: str) -> Path:
        """
        Get file path for a ticker and interval
        Returns: ./data/market_data/15min/RELIANCE-15min.json
        """
        interval_dir = self.base_path / interval
        interval_dir.mkdir(exist_ok=True)
        return interval_dir / f"{ticker}-{interval}.json"
    
    def read_data(self, ticker: str, interval: str) -> Optional[Dict[str, Any]]:
        """
        Read market data from file (thread-safe)
        Returns None if file doesn't exist
        """
        file_path = self._get_file_path(ticker, interval)
        
        if not file_path.exists():
            logger.debug(f"No data file found: {file_path}")
            return None
        
        with self._thread_lock:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    # Try to acquire lock, but continue even if it fails
                    with FileLock(f, shared=True):
                        data = json.load(f)
                        logger.debug(f"Read {len(data.get('data', []))} records from {ticker}-{interval}")
                        return data
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in {file_path}: {e}")
                return None
            except Exception as e:
                logger.error(f"Error reading {file_path}: {e}")
                return None
    
    def write_data(self, market_data: MarketDataResponse) -> bool:
        """
        Write market data to file (thread-safe)
        Returns True if successful
        """
        file_path = self._get_file_path(market_data.ticker, market_data.interval)
        temp_path = file_path.with_suffix('.tmp')
        
        with self._thread_lock:
            try:
                # Convert to dict for JSON serialization
                data_dict = {
                    "ticker": market_data.ticker,
                    "interval": market_data.interval,
                    "source": market_data.source,
                    "fetchedAt": market_data.fetchedAt.isoformat(),
                    "recordCount": market_data.recordCount,
                    "data": [
                        {
                            "timestamp": candle.timestamp.isoformat(),
                            "open": candle.open,
                            "high": candle.high,
                            "low": candle.low,
                            "close": candle.close,
                            "volume": candle.volume,
                        }
                        for candle in market_data.data
                    ]
                }
                
                # Write to temporary file first
                with open(temp_path, 'w', encoding='utf-8') as f:
                    # Try to acquire lock, but continue even if it fails
                    with FileLock(f, shared=False):
                        json.dump(data_dict, f, indent=2)
                
                # Atomic rename (Windows-compatible)
                if file_path.exists():
                    try:
                        file_path.unlink()  # Delete existing file first on Windows
                    except Exception as e:
                        logger.warning(f"Could not delete old file: {e}")
                
                temp_path.rename(file_path)
                
                logger.info(f"✅ Wrote {market_data.recordCount} records to {file_path.name}")
                return True
                
            except Exception as e:
                logger.error(f"Error writing to {file_path}: {e}")
                # Cleanup temp file if exists
                if temp_path.exists():
                    try:
                        temp_path.unlink()
                    except:
                        pass
                return False
    
    def file_exists(self, ticker: str, interval: str) -> bool:
        """Check if data file exists"""
        return self._get_file_path(ticker, interval).exists()
    
    def get_file_info(self, ticker: str, interval: str) -> Optional[Dict[str, Any]]:
        """Get metadata about data file"""
        file_path = self._get_file_path(ticker, interval)
        
        if not file_path.exists():
            return None
        
        try:
            stat = file_path.stat()
            data = self.read_data(ticker, interval)
            
            return {
                "path": str(file_path),
                "size_bytes": stat.st_size,
                "size_mb": round(stat.st_size / (1024 * 1024), 2),
                "modified": datetime.fromtimestamp(stat.st_mtime),
                "record_count": len(data.get('data', [])) if data else 0,
            }
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return None
    
    def list_all_files(self) -> list:
        """List all market data files"""
        files = []
        for interval_dir in self.base_path.iterdir():
            if not interval_dir.is_dir():
                continue
            
            for file_path in interval_dir.glob("*.json"):
                try:
                    files.append({
                        "path": str(file_path),
                        "interval": interval_dir.name,
                        "ticker": file_path.stem.rsplit('-', 1)[0],
                        "size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
                    })
                except Exception as e:
                    logger.warning(f"Could not process {file_path}: {e}")
        
        return files