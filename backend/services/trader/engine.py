"""
Trading Engine - Executes buy orders based on signals
"""
import uuid
from datetime import datetime
from typing import Optional, Dict
import asyncio

from services.trader.brokers.paper_trade import PaperTradeBroker
from services.trader.brokers.angel import AngelOneBroker
from common.firebase_client import get_firestore
from common.logging_utils import get_logger
from models.trades import Trade, TradeRequest
from models.signals import Signal
from models.portfolio import Position

logger = get_logger(__name__)


class TradingEngine:
    """Main trading engine for executing orders"""
    
    def __init__(self):
        self.db = get_firestore()
        
        # Initialize brokers
        self.brokers = {
            'paper': PaperTradeBroker()
        }

        # Initialize AngelOne if credentials available
        settings = get_settings()
        if settings.ANGEL_API_KEY and settings.ANGEL_CLIENT_ID:
            try:
                # Note: You'll need to add these to config.py and get from user config
                angel_broker = AngelOneBroker(
                    api_key=settings.ANGEL_API_KEY,
                    client_id=settings.ANGEL_CLIENT_ID,
                    password="",  # Get from user config
                    totp_secret=""  # Get from user config
                )
                self.brokers['angel'] = angel_broker
                logger.info("✅ AngelOne broker initialized")
            except Exception as e:
                logger.error(f"Failed to initialize AngelOne broker: {e}")
    
    async def execute_signal(
        self,
        signal_id: str,
        user_id: str,
        mode: str = "paper",
        quantity: Optional[int] = None
    ) -> Optional[Trade]:
        """
        Execute a trade based on a signal
        
        Args:
            signal_id: ID of the signal to execute
            user_id: User executing the trade
            mode: Trading mode (auto, manual, paper)
            quantity: Number of shares (None = calculate based on risk)
        
        Returns:
            Trade object if successful, None otherwise
        """
        try:
            # Get signal from Firebase
            signal_doc = self.db.collection('signals').document(signal_id).get()
            
            if not signal_doc.exists:
                logger.error(f"Signal not found: {signal_id}")
                return None
            
            signal_data = signal_doc.to_dict()
            signal = Signal(**signal_data)
            
            # Check if signal is still valid
            if signal.status != "pending":
                logger.warning(f"Signal {signal_id} is not pending (status: {signal.status})")
                return None
            
            if datetime.now() > signal.expiresAt:
                logger.warning(f"Signal {signal_id} has expired")
                self._update_signal_status(signal_id, "expired")
                return None
            
            # Get user config for position sizing
            user_config = self._get_user_config(user_id)
            
            # Calculate quantity if not provided
            if quantity is None:
                quantity = self._calculate_position_size(signal, user_config)
            
            if quantity <= 0:
                logger.error(f"Invalid quantity calculated: {quantity}")
                return None
            
            # Select broker
            broker = self.brokers.get(mode, self.brokers['paper'])
            
            # Execute order
            logger.info(
                f"Executing {signal.type.upper()} order: "
                f"{quantity} shares of {signal.ticker} at ₹{signal.price}"
            )
            
            order_result = await broker.place_order(
                ticker=signal.ticker,
                direction=signal.type,
                quantity=quantity,
                price=signal.price
            )
            
            if not order_result['success']:
                logger.error(f"Order execution failed: {order_result.get('error')}")
                return None
            
            # Create trade record
            trade = self._create_trade_record(
                signal=signal,
                user_id=user_id,
                quantity=quantity,
                order_result=order_result,
                mode=mode
            )
            
            # Save trade to Firebase
            self._save_trade(trade)
            
            # Update signal status
            self._update_signal_status(signal_id, "executed", trade.tradeId)
            
            # If buy order, create position
            if signal.type == "buy":
                position = self._create_position(trade, signal)
                self._save_position(user_id, position)
            
            # Update portfolio
            self._update_portfolio(user_id)
            
            logger.info(f"✅ Trade executed successfully: {trade.tradeId}")
            
            return trade
            
        except Exception as e:
            logger.error(f"Error executing signal {signal_id}: {e}")
            return None
    
    def _calculate_position_size(self, signal: Signal, user_config: Dict) -> int:
        """
        Calculate position size based on risk management rules
        
        Risk per trade = Available funds * Risk percentage
        Position size = Risk per trade / (Entry price - Stop loss)
        """
        # Get risk parameters
        risk_appetite = user_config.get('riskAppetite', 'medium')
        risk_map = {'low': 0.01, 'medium': 0.02, 'high': 0.03}  # 1%, 2%, 3%
        risk_percent = risk_map.get(risk_appetite, 0.02)
        
        available_funds = user_config.get('availableFunds', 100000)
        max_per_trade = user_config.get('maxPerTrade', 10000)
        
        # Calculate risk per trade
        risk_amount = available_funds * risk_percent
        
        # Calculate position size based on stop loss
        price = signal.price
        stop_loss = signal.stopLoss
        risk_per_share = abs(price - stop_loss)
        
        if risk_per_share <= 0:
            logger.error("Invalid stop loss - cannot calculate position size")
            return 0
        
        # Quantity based on risk
        quantity = int(risk_amount / risk_per_share)
        
        # Apply maximum per trade limit
        max_quantity = int(max_per_trade / price)
        quantity = min(quantity, max_quantity)
        
        # Ensure at least 1 share
        quantity = max(quantity, 1)
        
        logger.debug(
            f"Position sizing: Risk={risk_amount:.2f}, "
            f"RiskPerShare={risk_per_share:.2f}, Qty={quantity}"
        )
        
        return quantity
    
    def _create_trade_record(
        self,
        signal: Signal,
        user_id: str,
        quantity: int,
        order_result: Dict,
        mode: str
    ) -> Trade:
        """Create trade record from signal and order result"""
        
        trade_id = str(uuid.uuid4())
        now = datetime.now()
        
        trade = Trade(
            tradeId=trade_id,
            userId=user_id,
            ticker=signal.ticker,
            direction=signal.type,
            quantity=quantity,
            price=signal.price,
            totalAmount=signal.price * quantity,
            tradingMode=mode,
            linkedSignalId=signal.signalId,
            strategyUsed=signal.strategyId,
            broker=order_result.get('broker', 'paper'),
            brokerOrderId=order_result.get('orderId'),
            brokerStatus=order_result.get('status', 'complete'),
            status="success",
            timestamp=now,
            executedAt=now
        )
        
        return trade
    
    def _create_position(self, trade: Trade, signal: Signal) -> Position:
        """Create position record from trade"""
        
        position_id = str(uuid.uuid4())
        now = datetime.now()
        
        position = Position(
            positionId=position_id,
            ticker=trade.ticker,
            quantity=trade.quantity,
            avgEntryPrice=trade.price,
            totalInvested=trade.totalAmount,
            entryDate=trade.executedAt,
            linkedSignalId=trade.linkedSignalId,
            strategyUsed=trade.strategyUsed,
            currentPrice=trade.price,
            currentValue=trade.totalAmount,
            unrealizedPnL=0,
            unrealizedPnLPercent=0,
            stopLoss=signal.stopLoss,
            target=signal.target,
            trailingStopLoss=False,
            status="open",
            createdAt=now,
            updatedAt=now
        )
        
        return position
    
    def _save_trade(self, trade: Trade):
        """Save trade to Firebase"""
        try:
            doc_ref = self.db.collection('trades').document(trade.tradeId)
            doc_ref.set(trade.dict())
            logger.debug(f"Saved trade {trade.tradeId}")
        except Exception as e:
            logger.error(f"Error saving trade: {e}")
    
    def _save_position(self, user_id: str, position: Position):
        """Save position to Firebase"""
        try:
            doc_ref = self.db.collection('portfolios').document(user_id)\
                .collection('positions').document(position.positionId)
            doc_ref.set(position.dict())
            logger.debug(f"Saved position {position.positionId}")
        except Exception as e:
            logger.error(f"Error saving position: {e}")
    
    def _update_signal_status(
        self,
        signal_id: str,
        status: str,
        trade_id: Optional[str] = None
    ):
        """Update signal status in Firebase"""
        try:
            doc_ref = self.db.collection('signals').document(signal_id)
            update_data = {
                'status': status,
                'executedAt': datetime.now()
            }
            if trade_id:
                update_data['linkedTradeId'] = trade_id
            
            doc_ref.update(update_data)
            logger.debug(f"Updated signal {signal_id} status to {status}")
        except Exception as e:
            logger.error(f"Error updating signal status: {e}")
    
    def _get_user_config(self, user_id: str) -> Dict:
        """Get user configuration from Firebase"""
        try:
            doc = self.db.collection('customer_configs').document(user_id).get()
            if doc.exists:
                return doc.to_dict()
            else:
                # Return default config
                return {
                    'riskAppetite': 'medium',
                    'availableFunds': 100000,
                    'maxPerTrade': 10000,
                }
        except Exception as e:
            logger.error(f"Error getting user config: {e}")
            return {}
    
    def _update_portfolio(self, user_id: str):
        """Update portfolio summary"""
        try:
            # This will be implemented in portfolio manager
            logger.debug(f"Portfolio update queued for user {user_id}")
        except Exception as e:
            logger.error(f"Error updating portfolio: {e}")