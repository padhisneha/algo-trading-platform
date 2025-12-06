"""
Portfolio Manager - Monitor positions and manage exits
"""
from typing import List, Dict, Optional
from datetime import datetime
import uuid

from common.firebase_client import get_firestore
from common.logging_utils import get_logger
from models.portfolio import Position, Portfolio
from services.data_fetcher.file_manager import DataFileManager

logger = get_logger(__name__)


class PortfolioManager:
    """Manages open positions and executes exits"""
    
    def __init__(self):
        self.db = get_firestore()
        self.file_manager = DataFileManager()
    
    def get_user_portfolio(self, user_id: str) -> Optional[Portfolio]:
        """Get portfolio summary for a user"""
        try:
            doc = self.db.collection('portfolios').document(user_id).get()
            
            if doc.exists:
                return Portfolio(**doc.to_dict())
            else:
                # Create new portfolio
                return self._create_empty_portfolio(user_id)
                
        except Exception as e:
            logger.error(f"Error getting portfolio for user {user_id}: {e}")
            return None
    
    def get_open_positions(self, user_id: str) -> List[Position]:
        """Get all open positions for a user"""
        try:
            positions_ref = self.db.collection('portfolios').document(user_id)\
                .collection('positions')
            
            query = positions_ref.where('status', '==', 'open')
            docs = query.stream()
            
            positions = [Position(**doc.to_dict()) for doc in docs]
            
            return positions
            
        except Exception as e:
            logger.error(f"Error getting positions for user {user_id}: {e}")
            return []
    
    def update_position_prices(self, position: Position) -> Position:
        """Update position with current market price"""
        try:
            # Get latest market data
            data = self.file_manager.read_data(position.ticker, '1day')
            
            if not data or not data.get('data'):
                logger.warning(f"No market data for {position.ticker}")
                return position
            
            # Get latest price
            latest_candle = data['data'][-1]
            current_price = latest_candle['close']
            
            # Update position values
            position.currentPrice = current_price
            position.currentValue = current_price * position.quantity
            position.unrealizedPnL = position.currentValue - position.totalInvested
            position.unrealizedPnLPercent = (position.unrealizedPnL / position.totalInvested) * 100
            position.updatedAt = datetime.now()
            
            return position
            
        except Exception as e:
            logger.error(f"Error updating prices for {position.ticker}: {e}")
            return position
    
    def check_exit_conditions(self, position: Position) -> Optional[str]:
        """
        Check if position should be exited
        
        Returns:
            Exit reason if position should be closed, None otherwise
        """
        current_price = position.currentPrice
        
        # Check stop loss
        if current_price <= position.stopLoss:
            logger.info(
                f"⚠️ Stop loss hit for {position.ticker}: "
                f"Price={current_price:.2f}, SL={position.stopLoss:.2f}"
            )
            return "stop_loss"
        
        # Check target
        if current_price >= position.target:
            logger.info(
                f"🎯 Target hit for {position.ticker}: "
                f"Price={current_price:.2f}, Target={position.target:.2f}"
            )
            return "target"
        
        return None
    
    async def close_position(
        self,
        user_id: str,
        position_id: str,
        exit_reason: str,
        exit_price: Optional[float] = None
    ) -> bool:
        """
        Close an open position
        
        Args:
            user_id: User ID
            position_id: Position ID to close
            exit_reason: Reason for exit (stop_loss, target, manual, strategy_exit)
            exit_price: Exit price (if None, use current market price)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get position
            position_ref = self.db.collection('portfolios').document(user_id)\
                .collection('positions').document(position_id)
            
            position_doc = position_ref.get()
            
            if not position_doc.exists:
                logger.error(f"Position not found: {position_id}")
                return False
            
            position = Position(**position_doc.to_dict())
            
            if position.status != "open":
                logger.warning(f"Position {position_id} is not open")
                return False
            
            # Update position with current prices if not provided
            if exit_price is None:
                position = self.update_position_prices(position)
                exit_price = position.currentPrice
            
            # Calculate realized P&L
            exit_value = exit_price * position.quantity
            realized_pnl = exit_value - position.totalInvested
            realized_pnl_pct = (realized_pnl / position.totalInvested) * 100
            
            # Update position
            position.status = "closed"
            position.exitPrice = exit_price
            position.exitDate = datetime.now()
            position.exitReason = exit_reason
            position.realizedPnL = realized_pnl
            position.realizedPnLPercent = realized_pnl_pct
            position.updatedAt = datetime.now()
            
            # Save updated position
            position_ref.update(position.dict())
            
            # Create exit trade record
            await self._create_exit_trade(user_id, position)
            
            # Update portfolio summary
            await self.update_portfolio_summary(user_id)
            
            logger.info(
                f"✅ Closed position {position_id}: {position.ticker} "
                f"P&L: ₹{realized_pnl:.2f} ({realized_pnl_pct:.2f}%)"
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error closing position {position_id}: {e}")
            return False
    
    async def monitor_all_positions(self):
        """Monitor all open positions for all users"""
        try:
            logger.info("🔍 Monitoring all open positions...")
            
            # Get all users with portfolios
            portfolios = self.db.collection('portfolios').stream()
            
            exit_count = 0
            
            for portfolio_doc in portfolios:
                user_id = portfolio_doc.id
                
                # Get open positions for this user
                positions = self.get_open_positions(user_id)
                
                for position in positions:
                    # Update current prices
                    position = self.update_position_prices(position)
                    
                    # Check exit conditions
                    exit_reason = self.check_exit_conditions(position)
                    
                    if exit_reason:
                        # Close position
                        success = await self.close_position(
                            user_id=user_id,
                            position_id=position.positionId,
                            exit_reason=exit_reason
                        )
                        
                        if success:
                            exit_count += 1
                    else:
                        # Update position in Firebase with current prices
                        self._save_position_update(user_id, position)
            
            logger.info(f"✅ Position monitoring complete. Closed {exit_count} positions.")
            
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    async def update_portfolio_summary(self, user_id: str):
        """Update portfolio summary for a user"""
        try:
            # Get all positions
            positions_ref = self.db.collection('portfolios').document(user_id)\
                .collection('positions')
            
            open_positions = positions_ref.where('status', '==', 'open').stream()
            closed_positions = positions_ref.where('status', '==', 'closed').stream()
            
            # Calculate totals
            total_invested = 0
            current_value = 0
            total_pnl = 0
            open_count = 0
            closed_count = 0
            winning_trades = 0
            
            # Sum open positions
            for doc in open_positions:
                pos = doc.to_dict()
                total_invested += pos.get('totalInvested', 0)
                current_value += pos.get('currentValue', 0)
                open_count += 1
            
            # Count closed positions
            for doc in closed_positions:
                pos = doc.to_dict()
                total_pnl += pos.get('realizedPnL', 0)
                closed_count += 1
                if pos.get('realizedPnL', 0) > 0:
                    winning_trades += 1
            
            # Calculate metrics
            total_pnl += (current_value - total_invested)  # Add unrealized P&L
            total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0
            win_rate = (winning_trades / closed_count * 100) if closed_count > 0 else 0
            
            # Get user config for cash available
            config_doc = self.db.collection('customer_configs').document(user_id).get()
            cash_available = 100000  # Default
            if config_doc.exists:
                cash_available = config_doc.to_dict().get('availableFunds', 100000)
            
            # Create/update portfolio
            portfolio = Portfolio(
                userId=user_id,
                totalInvested=total_invested,
                currentValue=current_value,
                cashAvailable=cash_available - total_invested,
                totalPnL=total_pnl,
                totalPnLPercent=total_pnl_pct,
                openPositions=open_count,
                closedTrades=closed_count,
                winRate=win_rate,
                lastUpdated=datetime.now()
            )
            
            # Save to Firebase
            self.db.collection('portfolios').document(user_id).set(portfolio.dict())
            
            logger.debug(f"Updated portfolio summary for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error updating portfolio summary: {e}")
    
    async def _create_exit_trade(self, user_id: str, position: Position):
        """Create a trade record for position exit"""
        try:
            from models.trades import Trade
            
            trade = Trade(
                tradeId=str(uuid.uuid4()),
                userId=user_id,
                ticker=position.ticker,
                direction="sell",
                quantity=position.quantity,
                price=position.exitPrice,
                totalAmount=position.exitPrice * position.quantity,
                tradingMode="auto",
                linkedPositionId=position.positionId,
                strategyUsed=position.strategyUsed,
                broker="paper",
                status="success",
                timestamp=datetime.now(),
                executedAt=datetime.now()
            )
            
            # Save trade
            self.db.collection('trades').document(trade.tradeId).set(trade.dict())
            
            logger.debug(f"Created exit trade for position {position.positionId}")
            
        except Exception as e:
            logger.error(f"Error creating exit trade: {e}")
    
    def _save_position_update(self, user_id: str, position: Position):
        """Save position update to Firebase"""
        try:
            doc_ref = self.db.collection('portfolios').document(user_id)\
                .collection('positions').document(position.positionId)
            
            doc_ref.update({
                'currentPrice': position.currentPrice,
                'currentValue': position.currentValue,
                'unrealizedPnL': position.unrealizedPnL,
                'unrealizedPnLPercent': position.unrealizedPnLPercent,
                'updatedAt': position.updatedAt
            })
            
        except Exception as e:
            logger.error(f"Error saving position update: {e}")
    
    def _create_empty_portfolio(self, user_id: str) -> Portfolio:
        """Create empty portfolio for new user"""
        portfolio = Portfolio(
            userId=user_id,
            totalInvested=0,
            currentValue=0,
            cashAvailable=100000,
            totalPnL=0,
            totalPnLPercent=0,
            openPositions=0,
            closedTrades=0,
            winRate=0,
            lastUpdated=datetime.now()
        )
        
        # Save to Firebase
        self.db.collection('portfolios').document(user_id).set(portfolio.dict())
        
        return portfolio