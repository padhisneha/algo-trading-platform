"""
Validation Utilities
"""
import re
from typing import Optional


def validate_ticker(ticker: str) -> bool:
    """
    Validate ticker symbol
    
    Args:
        ticker: Ticker symbol to validate
    
    Returns:
        True if valid, False otherwise
    """
    if not ticker:
        return False
    
    # Ticker should be alphanumeric, uppercase, 1-20 characters
    pattern = r'^[A-Z0-9]{1,20}$'
    
    return bool(re.match(pattern, ticker.upper()))


def validate_price(price: float) -> bool:
    """
    Validate price
    
    Args:
        price: Price to validate
    
    Returns:
        True if valid, False otherwise
    """
    return price > 0


def validate_quantity(quantity: int) -> bool:
    """
    Validate quantity
    
    Args:
        quantity: Quantity to validate
    
    Returns:
        True if valid, False otherwise
    """
    return quantity > 0 and quantity <= 100000


def validate_email(email: str) -> bool:
    """
    Validate email address
    
    Args:
        email: Email to validate
    
    Returns:
        True if valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_interval(interval: str) -> bool:
    """
    Validate data interval
    
    Args:
        interval: Interval to validate
    
    Returns:
        True if valid, False otherwise
    """
    valid_intervals = ['15min', '1hr', '1day']
    return interval in valid_intervals


def validate_trading_mode(mode: str) -> bool:
    """
    Validate trading mode
    
    Args:
        mode: Mode to validate
    
    Returns:
        True if valid, False otherwise
    """
    valid_modes = ['auto', 'manual', 'paper']
    return mode in valid_modes


def validate_risk_appetite(risk: str) -> bool:
    """
    Validate risk appetite
    
    Args:
        risk: Risk level to validate
    
    Returns:
        True if valid, False otherwise
    """
    valid_risks = ['low', 'medium', 'high']
    return risk in valid_risks


def validate_date_format(date_str: str) -> bool:
    """
    Validate date format (YYYY-MM-DD)
    
    Args:
        date_str: Date string to validate
    
    Returns:
        True if valid, False otherwise
    """
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    return bool(re.match(pattern, date_str))


def sanitize_ticker(ticker: str) -> str:
    """
    Sanitize ticker symbol
    
    Args:
        ticker: Ticker to sanitize
    
    Returns:
        Sanitized ticker
    """
    # Remove special characters and convert to uppercase
    return re.sub(r'[^A-Z0-9]', '', ticker.upper())