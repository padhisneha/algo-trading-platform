"""
Test script to verify setup
"""
import sys

print(f"Python version: {sys.version}")

print("\n✅ Testing imports...")

try:
    import fastapi
    print(f"✅ FastAPI {fastapi.__version__}")
except ImportError as e:
    print(f"❌ FastAPI: {e}")

try:
    import uvicorn
    print(f"✅ Uvicorn")
except ImportError as e:
    print(f"❌ Uvicorn: {e}")

try:
    import pandas as pd
    print(f"✅ Pandas {pd.__version__}")
except ImportError as e:
    print(f"❌ Pandas: {e}")

try:
    import numpy as np
    print(f"✅ Numpy {np.__version__}")
except ImportError as e:
    print(f"❌ Numpy: {e}")

try:
    import firebase_admin
    print(f"✅ Firebase Admin {firebase_admin.__version__}")
except ImportError as e:
    print(f"❌ Firebase Admin: {e}")

try:
    from anthropic import Anthropic
    print(f"✅ Anthropic SDK")
except ImportError as e:
    print(f"❌ Anthropic: {e}")

try:
    import yfinance as yf
    print(f"✅ yfinance")
except ImportError as e:
    print(f"❌ yfinance: {e}")

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    print(f"✅ APScheduler")
except ImportError as e:
    print(f"❌ APScheduler: {e}")

try:
    from cryptography.fernet import Fernet
    print(f"✅ Cryptography")
except ImportError as e:
    print(f"❌ Cryptography: {e}")

print("\n✅ Testing custom indicators...")
try:
    from utils.indicators import sma, ema, rsi
    import pandas as pd
    
    test_data = pd.Series([100, 102, 101, 103, 105, 104, 106, 108, 107, 109])
    sma_result = sma(test_data, 5)
    print(f"✅ SMA calculation works: {sma_result.iloc[-1]:.2f}")
    
    rsi_result = rsi(test_data, 5)
    print(f"✅ RSI calculation works: {rsi_result.iloc[-1]:.2f}")
except Exception as e:
    print(f"❌ Indicators: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ Testing configuration...")
try:
    from common.config import get_settings
    settings = get_settings()
    print(f"✅ Config loaded - Environment: {settings.ENV}")
except Exception as e:
    print(f"❌ Config: {e}")
    import traceback
    traceback.print_exc()

print("\n✅ All tests completed!")