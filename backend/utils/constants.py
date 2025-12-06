"""
Constants
"""

# Trading Hours (IST)
MARKET_OPEN = "09:15"
MARKET_CLOSE = "15:30"
TIMEZONE = "Asia/Kolkata"

# Trading Holidays 2024-2025 (Indian Stock Market)
TRADING_HOLIDAYS = [
    # 2024
    "2024-01-26",  # Republic Day
    "2024-03-08",  # Mahashivratri
    "2024-03-25",  # Holi
    "2024-03-29",  # Good Friday
    "2024-04-11",  # Id-Ul-Fitr
    "2024-04-17",  # Ram Navami
    "2024-04-21",  # Mahavir Jayanti
    "2024-05-01",  # Maharashtra Day
    "2024-05-23",  # Buddha Pournima
    "2024-06-17",  # Bakri Eid
    "2024-07-17",  # Muharram
    "2024-08-15",  # Independence Day
    "2024-08-26",  # Janmashtami
    "2024-10-02",  # Mahatma Gandhi Jayanti
    "2024-10-12",  # Dussehra
    "2024-11-01",  # Diwali Laxmi Pujan
    "2024-11-15",  # Gurunanak Jayanti
    "2024-12-25",  # Christmas
    
    # 2025
    "2025-01-26",  # Republic Day
    "2025-02-26",  # Mahashivratri
    "2025-03-14",  # Holi
    "2025-03-31",  # Id-Ul-Fitr
    "2025-04-10",  # Mahavir Jayanti
    "2025-04-14",  # Dr. Ambedkar Jayanti
    "2025-04-18",  # Good Friday
    "2025-05-01",  # Maharashtra Day
    "2025-06-06",  # Bakri Eid
    "2025-08-15",  # Independence Day
    "2025-08-27",  # Janmashtami
    "2025-10-02",  # Mahatma Gandhi Jayanti
    "2025-10-21",  # Dussehra
    "2025-11-01",  # Diwali Laxmi Pujan
    "2025-11-05",  # Gurunanak Jayanti
    "2025-12-25",  # Christmas
]

# Broker Constants
BROKER_ZERODHA = "zerodha"
BROKER_ANGEL = "angel"
BROKER_PAPER = "paper"

# Trading Modes
MODE_AUTO = "auto"
MODE_MANUAL = "manual"
MODE_PAPER = "paper"

# Risk Levels
RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"

# Data Intervals
INTERVAL_15MIN = "15min"
INTERVAL_1HR = "1hr"
INTERVAL_1DAY = "1day"

# Signal Types
SIGNAL_BUY = "buy"
SIGNAL_SELL = "sell"

# Signal Status
STATUS_PENDING = "pending"
STATUS_EXECUTED = "executed"
STATUS_EXPIRED = "expired"
STATUS_REJECTED = "rejected"
STATUS_CANCELLED = "cancelled"

# Position Status
POSITION_OPEN = "open"
POSITION_CLOSED = "closed"

# Exit Reasons
EXIT_TARGET = "target"
EXIT_STOP_LOSS = "stop_loss"
EXIT_MANUAL = "manual"
EXIT_STRATEGY = "strategy_exit"

# API Rate Limits (requests per minute)
RATE_LIMIT_ZERODHA = 10
RATE_LIMIT_ANGEL = 10
RATE_LIMIT_YAHOO = 60

# Position Sizing
DEFAULT_RISK_PERCENT = {
    RISK_LOW: 0.01,      # 1% of capital
    RISK_MEDIUM: 0.02,   # 2% of capital
    RISK_HIGH: 0.03,     # 3% of capital
}

# Default Configuration
DEFAULT_INITIAL_CAPITAL = 100000
DEFAULT_MAX_PER_TRADE = 10000
DEFAULT_MAX_CONCURRENT_TRADES = 5

# Strategy Names
STRATEGY_MA_CROSSOVER = "ma_crossover"
STRATEGY_RSI = "rsi_strategy"
STRATEGY_BREAKOUT = "breakout"
STRATEGY_MACD = "macd_strategy"
STRATEGY_BOLLINGER = "bollinger_bands"

# File Extensions
FILE_JSON = ".json"
FILE_CSV = ".csv"
FILE_XLSX = ".xlsx"

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"