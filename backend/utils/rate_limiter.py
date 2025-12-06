"""
Rate limiter utility
"""
import time
from functools import wraps
from threading import Lock
from collections import deque
from datetime import datetime, timedelta

from common.logging_utils import get_logger

logger = get_logger(__name__)


class RateLimiter:
    """
    Simple rate limiter using sliding window
    """
    
    def __init__(self, max_calls: int, time_window: int):
        """
        Args:
            max_calls: Maximum number of calls allowed
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = deque()
        self.lock = Lock()
    
    def __call__(self, func):
        """Decorator to rate limit a function"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            with self.lock:
                now = datetime.now()
                
                # Remove old calls outside the time window
                while self.calls and (now - self.calls[0]) > timedelta(seconds=self.time_window):
                    self.calls.popleft()
                
                # Check if we've hit the limit
                if len(self.calls) >= self.max_calls:
                    # Calculate wait time
                    oldest_call = self.calls[0]
                    wait_time = (oldest_call + timedelta(seconds=self.time_window) - now).total_seconds()
                    
                    if wait_time > 0:
                        logger.warning(f"Rate limit reached. Waiting {wait_time:.2f} seconds...")
                        time.sleep(wait_time + 0.1)  # Add small buffer
                        
                        # Clean up again after waiting
                        while self.calls and (datetime.now() - self.calls[0]) > timedelta(seconds=self.time_window):
                            self.calls.popleft()
                
                # Record this call
                self.calls.append(datetime.now())
            
            # Execute the function
            return func(*args, **kwargs)
        
        return wrapper
    
    def wait_if_needed(self):
        """Manually check and wait if needed"""
        with self.lock:
            now = datetime.now()
            
            # Remove old calls
            while self.calls and (now - self.calls[0]) > timedelta(seconds=self.time_window):
                self.calls.popleft()
            
            # Check if we need to wait
            if len(self.calls) >= self.max_calls:
                oldest_call = self.calls[0]
                wait_time = (oldest_call + timedelta(seconds=self.time_window) - now).total_seconds()
                
                if wait_time > 0:
                    logger.info(f"⏳ Rate limiting: waiting {wait_time:.2f} seconds...")
                    time.sleep(wait_time + 0.1)