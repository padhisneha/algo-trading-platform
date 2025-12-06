"""
Helper Utilities
"""
from datetime import datetime, timedelta
from typing import Optional


def format_currency(amount: float, symbol: str = "₹") -> str:
    """
    Format amount as currency
    
    Args:
        amount: Amount to format
        symbol: Currency symbol
    
    Returns:
        Formatted string
    """
    return f"{symbol}{amount:,.2f}"


def format_percentage(value: float, decimal_places: int = 2) -> str:
    """
    Format value as percentage
    
    Args:
        value: Value to format
        decimal_places: Number of decimal places
    
    Returns:
        Formatted string
    """
    return f"{value:.{decimal_places}f}%"


def calculate_days_between(start_date: datetime, end_date: datetime) -> int:
    """
    Calculate number of days between two dates
    
    Args:
        start_date: Start date
        end_date: End date
    
    Returns:
        Number of days
    """
    delta = end_date - start_date
    return delta.days


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Calculate percentage change
    
    Args:
        old_value: Original value
        new_value: New value
    
    Returns:
        Percentage change
    """
    if old_value == 0:
        return 0
    
    return ((new_value - old_value) / old_value) * 100


def round_to_tick_size(price: float, tick_size: float = 0.05) -> float:
    """
    Round price to nearest tick size
    
    Args:
        price: Price to round
        tick_size: Tick size (default 0.05 for Indian markets)
    
    Returns:
        Rounded price
    """
    return round(price / tick_size) * tick_size


def is_market_open(now: Optional[datetime] = None) -> bool:
    """
    Check if market is currently open
    
    Args:
        now: Current time (default: now)
    
    Returns:
        True if market is open, False otherwise
    """
    from utils.constants import MARKET_OPEN, MARKET_CLOSE, TRADING_HOLIDAYS
    
    if now is None:
        now = datetime.now()
    
    # Check if weekend
    if now.weekday() >= 5:  # Saturday or Sunday
        return False
    
    # Check if holiday
    date_str = now.strftime('%Y-%m-%d')
    if date_str in TRADING_HOLIDAYS:
        return False
    
    # Check trading hours
    market_open_time = datetime.strptime(MARKET_OPEN, '%H:%M').time()
    market_close_time = datetime.strptime(MARKET_CLOSE, '%H:%M').time()
    
    current_time = now.time()
    
    return market_open_time <= current_time <= market_close_time


def get_next_trading_day(from_date: Optional[datetime] = None) -> datetime:
    """
    Get next trading day
    
    Args:
        from_date: Starting date (default: today)
    
    Returns:
        Next trading day
    """
    from utils.constants import TRADING_HOLIDAYS
    
    if from_date is None:
        from_date = datetime.now()
    
    next_day = from_date + timedelta(days=1)
    
    # Skip weekends and holidays
    while next_day.weekday() >= 5 or next_day.strftime('%Y-%m-%d') in TRADING_HOLIDAYS:
        next_day += timedelta(days=1)
    
    return next_day


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate string to max length
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
    
    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def generate_id(prefix: str = "") -> str:
    """
    Generate unique ID
    
    Args:
        prefix: Optional prefix
    
    Returns:
        Unique ID
    """
    import uuid
    
    unique_id = str(uuid.uuid4())
    
    if prefix:
        return f"{prefix}_{unique_id}"
    
    return unique_id