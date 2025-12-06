"""
Test Yahoo Finance with rate limiting
"""
import yfinance as yf
from datetime import datetime, timedelta
import time

def test_ticker(symbol):
    """Test fetching data for a ticker"""
    print(f"\n{'='*50}")
    print(f"Testing: {symbol}")
    print('='*50)
    
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        # Use download instead of Ticker (more reliable)
        df = yf.download(
            symbol,
            start=start_date,
            end=end_date,
            interval='1d',
            progress=False,
            show_errors=False
        )
        
        if df.empty:
            print("❌ No data returned")
            return False
        else:
            print(f"✅ Got {len(df)} records")
            print(f"Date range: {df.index[0].date()} to {df.index[-1].date()}")
            return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    finally:
        # Important: Wait between requests!
        time.sleep(3)


if __name__ == "__main__":
    print("Testing Yahoo Finance with rate limiting...")
    print("⏳ This will take a while due to rate limiting...")
    
    test_cases = [
        "TCS.NS",
        "INFY.NS",
        "SBIN.NS",
        "RELIANCE.NS",
    ]
    
    results = {}
    for ticker in test_cases:
        results[ticker] = test_ticker(ticker)
    
    print(f"\n{'='*50}")
    print("Summary:")
    print('='*50)
    for ticker, success in results.items():
        status = "✅ Success" if success else "❌ Failed"
        print(f"{ticker:20} {status}")