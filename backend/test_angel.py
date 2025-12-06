"""
Test AngelOne broker integration
"""
import asyncio
from services.trader.brokers.angel import AngelOneBroker
from common.logging_utils import setup_logging

setup_logging()


async def test_angel_broker():
    """Test AngelOne broker"""
    
    print("Testing AngelOne Broker Integration")
    print("=" * 70)
    
    # Initialize broker (replace with your credentials)
    broker = AngelOneBroker(
        api_key="YOUR_API_KEY",
        client_id="YOUR_CLIENT_ID",
        password="YOUR_PASSWORD",
        totp_secret="YOUR_TOTP_SECRET"
    )
    
    # Test connection
    print("\n1. Testing connection...")
    connected = await broker.connect()
    print(f"   Connection: {'✅ Success' if connected else '❌ Failed'}")
    
    if not connected:
        return
    
    # Test get funds
    print("\n2. Getting funds...")
    funds = await broker.get_funds()
    print(f"   Available Cash: ₹{funds.get('availableCash', 0):,.2f}")
    
    # Test get positions
    print("\n3. Getting positions...")
    positions = await broker.get_positions()
    print(f"   Open Positions: {len(positions)}")
    
    # Test get LTP
    print("\n4. Getting LTP for RELIANCE...")
    ltp = await broker.get_ltp("RELIANCE")
    if ltp:
        print(f"   RELIANCE LTP: ₹{ltp:.2f}")
    
    # Test paper order (don't place real order in test)
    print("\n5. Testing order placement (paper)...")
    print("   (Skipping actual order placement in test)")
    
    # Disconnect
    print("\n6. Disconnecting...")
    await broker.disconnect()
    print("   ✅ Disconnected")
    
    print("\n" + "=" * 70)
    print("Test completed!")


if __name__ == "__main__":
    asyncio.run(test_angel_broker())