"""
AngelOne Broker Integration
"""
import asyncio
from typing import Dict, Optional
from datetime import datetime
import pyotp

from SmartApi import SmartConnect
from common.logging_utils import get_logger
from common.config import get_settings

logger = get_logger(__name__)


class AngelOneBroker:
    """AngelOne broker implementation for real trading"""
    
    def __init__(self, api_key: str, client_id: str, password: str, totp_secret: str):
        """
        Initialize AngelOne broker
        
        Args:
            api_key: AngelOne API key
            client_id: Client ID
            password: Trading password
            totp_secret: TOTP secret for 2FA
        """
        self.name = "angel"
        self.api_key = api_key
        self.client_id = client_id
        self.password = password
        self.totp_secret = totp_secret
        
        self.smart_api = None
        self.session_token = None
        self.refresh_token = None
        self.feed_token = None
        
        logger.info("AngelOne broker initialized")
    
    async def connect(self) -> bool:
        """
        Connect to AngelOne API
        
        Returns:
            True if connected successfully
        """
        try:
            # Initialize SmartConnect
            self.smart_api = SmartConnect(api_key=self.api_key)
            
            # Generate TOTP
            totp = pyotp.TOTP(self.totp_secret)
            totp_code = totp.now()
            
            # Login
            data = self.smart_api.generateSession(
                clientCode=self.client_id,
                password=self.password,
                totp=totp_code
            )
            
            if data['status']:
                self.session_token = data['data']['jwtToken']
                self.refresh_token = data['data']['refreshToken']
                self.feed_token = self.smart_api.getfeedToken()
                
                logger.info("✅ Connected to AngelOne successfully")
                return True
            else:
                logger.error(f"AngelOne login failed: {data.get('message')}")
                return False
                
        except Exception as e:
            logger.error(f"AngelOne connection error: {e}")
            return False
    
    async def place_order(
        self,
        ticker: str,
        direction: str,
        quantity: int,
        price: float,
        order_type: str = "MARKET",
        product_type: str = "INTRADAY"
    ) -> Dict:
        """
        Place order on AngelOne
        
        Args:
            ticker: Stock symbol
            direction: 'buy' or 'sell'
            quantity: Number of shares
            price: Price per share (for limit orders)
            order_type: 'MARKET' or 'LIMIT'
            product_type: 'INTRADAY', 'DELIVERY', 'CARRYFORWARD'
        
        Returns:
            Order result dictionary
        """
        try:
            # Connect if not connected
            if not self.smart_api or not self.session_token:
                connected = await self.connect()
                if not connected:
                    return {
                        'success': False,
                        'error': 'Failed to connect to AngelOne'
                    }
            
            # Get symbol token
            symbol_token = await self._get_symbol_token(ticker)
            if not symbol_token:
                return {
                    'success': False,
                    'error': f'Symbol token not found for {ticker}'
                }
            
            # Prepare order parameters
            order_params = {
                "variety": "NORMAL",
                "tradingsymbol": ticker,
                "symboltoken": symbol_token,
                "transactiontype": "BUY" if direction.lower() == "buy" else "SELL",
                "exchange": "NSE",
                "ordertype": order_type,
                "producttype": product_type,
                "duration": "DAY",
                "quantity": str(quantity)
            }
            
            # Add price for limit orders
            if order_type == "LIMIT":
                order_params["price"] = str(price)
            
            logger.info(f"Placing AngelOne order: {order_params}")
            
            # Place order
            order_response = self.smart_api.placeOrder(order_params)
            
            if order_response['status']:
                order_id = order_response['data']['orderid']
                
                logger.info(f"✅ AngelOne order placed: {order_id}")
                
                return {
                    'success': True,
                    'orderId': order_id,
                    'broker': 'angel',
                    'status': 'pending',
                    'ticker': ticker,
                    'direction': direction,
                    'quantity': quantity,
                    'price': price,
                    'totalAmount': price * quantity,
                    'orderType': order_type,
                    'productType': product_type
                }
            else:
                error_msg = order_response.get('message', 'Unknown error')
                logger.error(f"AngelOne order failed: {error_msg}")
                
                return {
                    'success': False,
                    'error': error_msg
                }
                
        except Exception as e:
            logger.error(f"AngelOne order placement error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def get_order_status(self, order_id: str) -> Dict:
        """
        Get order status from AngelOne
        
        Args:
            order_id: Order ID
        
        Returns:
            Order status dictionary
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            order_book = self.smart_api.orderBook()
            
            if order_book['status']:
                orders = order_book['data']
                
                for order in orders:
                    if order['orderid'] == order_id:
                        return {
                            'orderId': order_id,
                            'status': order['orderstatus'],
                            'tradingSymbol': order['tradingsymbol'],
                            'quantity': int(order['quantity']),
                            'filledQuantity': int(order['filledshares']),
                            'price': float(order['price']),
                            'averagePrice': float(order['averageprice']) if order.get('averageprice') else 0
                        }
                
                return {'orderId': order_id, 'status': 'not_found'}
            else:
                return {'orderId': order_id, 'status': 'error', 'error': order_book.get('message')}
                
        except Exception as e:
            logger.error(f"Error getting order status: {e}")
            return {'orderId': order_id, 'status': 'error', 'error': str(e)}
    
    async def cancel_order(self, order_id: str, variety: str = "NORMAL") -> bool:
        """
        Cancel order
        
        Args:
            order_id: Order ID to cancel
            variety: Order variety
        
        Returns:
            True if cancelled successfully
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            response = self.smart_api.cancelOrder(
                orderid=order_id,
                variety=variety
            )
            
            if response['status']:
                logger.info(f"✅ Order cancelled: {order_id}")
                return True
            else:
                logger.error(f"Order cancellation failed: {response.get('message')}")
                return False
                
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return False
    
    async def get_positions(self) -> list:
        """
        Get current positions
        
        Returns:
            List of positions
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            positions = self.smart_api.position()
            
            if positions['status']:
                return positions['data']
            else:
                logger.error(f"Failed to get positions: {positions.get('message')}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    async def get_holdings(self) -> list:
        """
        Get holdings
        
        Returns:
            List of holdings
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            holdings = self.smart_api.holding()
            
            if holdings['status']:
                return holdings['data']
            else:
                logger.error(f"Failed to get holdings: {holdings.get('message')}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting holdings: {e}")
            return []
    
    async def get_funds(self) -> Dict:
        """
        Get available funds
        
        Returns:
            Funds information
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            rms = self.smart_api.rmsLimit()
            
            if rms['status']:
                data = rms['data']
                return {
                    'availableCash': float(data.get('availablecash', 0)),
                    'utilisedAmount': float(data.get('utilisedpayout', 0)),
                    'marginUsed': float(data.get('m2munrealized', 0))
                }
            else:
                logger.error(f"Failed to get funds: {rms.get('message')}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting funds: {e}")
            return {}
    
    async def get_ltp(self, ticker: str, exchange: str = "NSE") -> Optional[float]:
        """
        Get Last Traded Price
        
        Args:
            ticker: Stock symbol
            exchange: Exchange (NSE/BSE)
        
        Returns:
            Last traded price
        """
        try:
            if not self.smart_api:
                await self.connect()
            
            symbol_token = await self._get_symbol_token(ticker)
            if not symbol_token:
                return None
            
            ltp_data = self.smart_api.ltpData(
                exchange=exchange,
                tradingsymbol=ticker,
                symboltoken=symbol_token
            )
            
            if ltp_data['status']:
                return float(ltp_data['data']['ltp'])
            else:
                logger.error(f"Failed to get LTP: {ltp_data.get('message')}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting LTP: {e}")
            return None
    
    async def _get_symbol_token(self, ticker: str) -> Optional[str]:
        """
        Get symbol token for a ticker
        
        This is a simplified version. In production, you should:
        1. Download the instrument file from AngelOne
        2. Parse it and cache the mappings
        3. Look up the symbol token
        
        For now, returning None which will need to be handled
        """
        # TODO: Implement proper symbol token lookup
        # You need to download and parse the instrument file
        # https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json
        
        logger.warning(f"Symbol token lookup not implemented for {ticker}")
        return None
    
    async def disconnect(self):
        """Disconnect from AngelOne"""
        try:
            if self.smart_api:
                self.smart_api.terminateSession(self.client_id)
                logger.info("✅ Disconnected from AngelOne")
        except Exception as e:
            logger.error(f"Error disconnecting: {e}")