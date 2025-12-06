# Algo Trading Platform - Backend

A comprehensive algorithmic trading platform with automated scanning, signal generation, trade execution, and portfolio management.

## Features

- 📊 **Multi-Source Data Fetching** - Yahoo Finance, Zerodha, AngelOne
- 🔍 **Strategy Scanner** - 5 built-in strategies (MA Crossover, RSI, Breakout, MACD, Bollinger Bands)
- 💹 **Automated Trading** - Paper trading, Manual, and Auto modes
- 📈 **Portfolio Management** - Real-time position monitoring, stop-loss/target tracking
- 📉 **Backtesting** - Test strategies on historical data
- 🔔 **Notifications** - Signal alerts, execution updates
- 🗓️ **Scheduler** - Automated data fetching and scanning
- 🔥 **Firebase Integration** - Real-time database and authentication

## Tech Stack

- **Python 3.10+** - Backend runtime
- **FastAPI** - REST API framework
- **Firebase** - Database, authentication, storage
- **APScheduler** - Background job scheduling
- **pandas/numpy** - Data analysis
- **TA-Lib** - Technical indicators

## Installation

### Prerequisites

- Python 3.10 or higher
- Firebase project with Firestore enabled
- Firebase service account key

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd algo-trading-platform/backend
```

2. **Create virtual environment**
```bash
python -m venv venv

# Windows
.\venv\Scripts\Activate.ps1

# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your credentials
# - Firebase credentials path
# - API keys (Anthropic, Zerodha, AngelOne)
# - Encryption key
```

5. **Place Firebase service account key**
```bash
# Download from Firebase Console and place as:
backend/firebase-key.json
```

## Usage

### Start API Server
```bash
# Development mode (with auto-reload)
python -m api.main

# Or using uvicorn directly
uvicorn api.main:app --reload --port 8000
```

API will be available at: http://localhost:8000
API Documentation: http://localhost:8000/docs

### CLI Tools

#### Data Fetcher
```bash
# Fetch data for single ticker
python -m services.data_fetcher.main --ticker RELIANCE --interval 1day --days 30

# Fetch all tickers
python -m services.data_fetcher.main --all
```

#### Scanner
```bash
# Scan single ticker
python -m services.scanner.main --ticker TCS --interval 1day

# Scan all tickers
python -m services.scanner.main --all --interval 1day

# Scan with specific strategy
python -m services.scanner.main --all --strategy ma_crossover
```

#### Portfolio Manager
```bash
# Monitor all positions
python -m services.portfolio_manager.main --monitor

# View user portfolio
python -m services.portfolio_manager.main --user user-123

# Refresh all portfolios
python -m services.portfolio_manager.main --refresh
```

#### Backtester
```bash
# Run backtest
python -m services.backtester.main \
  --ticker RELIANCE \
  --strategy ma_crossover \
  --interval 1day \
  --start 2024-01-01 \
  --end 2024-11-01 \
  --capital 100000
```

## Project Structure
```
backend/
├── api/                    # FastAPI application
│   ├── routes/            # API endpoints
│   └── main.py            # API entry point
├── common/                # Shared utilities
│   ├── config.py          # Configuration
│   ├── firebase_client.py # Firebase setup
│   └── logging_utils.py   # Logging
├── models/                # Pydantic models
├── services/              # Business logic
│   ├── data_fetcher/     # Market data fetching
│   ├── scanner/          # Strategy scanning
│   ├── trader/           # Trade execution
│   ├── portfolio_manager/# Position management
│   └── backtester/       # Strategy backtesting
├── scheduler/             # Background jobs
├── utils/                 # Utility functions
└── tests/                 # Test cases
```

## API Endpoints

### Data Fetching
- `POST /api/data/fetch` - Trigger data fetch
- `GET /api/data/status/{ticker}` - Get data status
- `GET /api/data/files` - List data files

### Scanner
- `POST /api/scanner/scan` - Run strategy scan
- `GET /api/scanner/strategies` - List strategies
- `GET /api/scanner/signals` - Get signals

### Trading
- `POST /api/trading/execute` - Execute trade
- `GET /api/trading/trades/{user_id}` - Get user trades

### Portfolio
- `GET /api/portfolio/{user_id}` - Get portfolio
- `GET /api/portfolio/{user_id}/positions` - Get positions
- `POST /api/portfolio/{user_id}/positions/{position_id}/close` - Close position

### Backtesting
- `POST /api/backtest/run` - Run backtest
- `GET /api/backtest/results` - List results

## Configuration

### Environment Variables
```env
# Firebase
FIREBASE_CREDENTIALS_PATH=./firebase-key.json

# API Keys
ANTHROPIC_API_KEY=sk-ant-xxxxx
ZERODHA_API_KEY=your_key
ZERODHA_API_SECRET=your_secret
ANGEL_API_KEY=your_key
ANGEL_CLIENT_ID=your_client_id

# Encryption
ENCRYPTION_KEY=your_32_byte_key

# Environment
ENV=development
DEBUG=true
```

### System Configuration

Edit in Firebase Console under `config/system` collection:
- Global tickers list
- Enabled strategies
- Trading hours
- Job schedules
- Feature flags

## Strategies

### Built-in Strategies

1. **MA Crossover** - Moving average crossover signals
2. **RSI Strategy** - Oversold/overbought detection
3. **Breakout** - Price breakout with volume confirmation
4. **MACD** - MACD line/signal line crossover
5. **Bollinger Bands** - Mean reversion at bands

### Adding Custom Strategies

1. Create new file in `services/scanner/strategies/`
2. Inherit from `BaseStrategy`
3. Implement `analyze()` method
4. Strategy will be auto-loaded

Example:
```python
from services.scanner.strategies.base_strategy import BaseStrategy

class MyStrategy(BaseStrategy):
    def __init__(self, config=None):
        super().__init__("my_strategy", config)
    
    def get_required_periods(self) -> int:
        return 50
    
    def analyze(self, df, ticker, interval):
        # Your strategy logic
        return signal_dict or None
```

## Scheduled Jobs

Jobs run automatically via APScheduler:

- **Data Fetching**: Every 15 min during market hours
- **Strategy Scanning**: Every 30 min during market hours
- **Position Monitoring**: Every 2 min during market hours
- **Portfolio Updates**: Every 15 min
- **Market Open Setup**: 9:00 AM
- **Market Close Cleanup**: 4:00 PM

## Development

### Running Tests
```bash
pytest tests/
```

### Code Formatting
```bash
black .
ruff check .
```

### Adding New Dependencies
```bash
pip install package-name
pip freeze > requirements.txt
```

## Deployment

### Production Setup

1. Set `ENV=production` in `.env`
2. Set `DEBUG=false`
3. Use production Firebase project
4. Enable proper security rules
5. Use HTTPS for API
6. Set up monitoring and alerts

### Docker Deployment
```bash
# Build image
docker build -t algo-trading-backend .

# Run container
docker run -p 8000:8000 \
  -e FIREBASE_CREDENTIALS_PATH=/app/firebase-key.json \
  -v $(pwd)/firebase-key.json:/app/firebase-key.json \
  algo-trading-backend
```

## Troubleshooting

### Firebase Connection Issues
- Verify `firebase-key.json` exists and is valid
- Check Firebase project has Firestore enabled
- Verify service account has proper permissions

### Data Fetch Failures
- Check if using mock data: `use_mock=True` in DataFetcherService
- For real data, verify broker API credentials
- Check API rate limits

### Strategy Not Loading
- Ensure strategy file is in `services/scanner/strategies/`
- Strategy class must inherit from `BaseStrategy`
- Check logs for import errors

## Support

For issues, questions, or contributions:
- GitHub Issues: [repository-url]/issues
- Documentation: [documentation-url]

## License

[Your License Here]