"""
Trading API Routes
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from services.trader.engine import TradingEngine
from common.logging_utils import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/trading", tags=["trading"])


# Request/Response Models
class ExecuteTradeRequest(BaseModel):
    """Request to execute a trade"""
    signalId: str
    userId: str
    mode: str = "paper"
    quantity: Optional[int] = None


class ExecuteTradeResponse(BaseModel):
    """Response for trade execution"""
    message: str
    tradeId: Optional[str] = None
    status: str


class TradeResponse(BaseModel):
    """Trade information response"""
    tradeId: str
    ticker: str
    direction: str
    quantity: int
    price: float
    totalAmount: float
    status: str
    timestamp: datetime


# Background task for trade execution
async def execute_trade_task(
    signal_id: str,
    user_id: str,
    mode: str,
    quantity: Optional[int]
):
    """Background task to execute trade"""
    try:
        engine = TradingEngine()
        trade = await engine.execute_signal(
            signal_id=signal_id,
            user_id=user_id,
            mode=mode,
            quantity=quantity
        )
        
        if trade:
            logger.info(f"✅ Trade executed: {trade.tradeId}")
        else:
            logger.error(f"❌ Trade execution failed for signal {signal_id}")
            
    except Exception as e:
        logger.error(f"Error in trade execution task: {e}")


@router.post("/execute", response_model=ExecuteTradeResponse)
async def execute_trade(
    request: ExecuteTradeRequest,
    background_tasks: BackgroundTasks
):
    """
    Execute a trade based on a signal
    
    Example: POST /api/trading/execute
    {
        "signalId": "abc-123",
        "userId": "user-456",
        "mode": "paper",
        "quantity": 10
    }
    """
    try:
        # Add to background tasks
        background_tasks.add_task(
            execute_trade_task,
            signal_id=request.signalId,
            user_id=request.userId,
            mode=request.mode,
            quantity=request.quantity
        )
        
        return ExecuteTradeResponse(
            message=f"Trade execution started for signal {request.signalId}",
            status="queued"
        )
        
    except Exception as e:
        logger.error(f"Error queuing trade: {e}")
        raise HTTPException(500, str(e))


@router.get("/trades/{user_id}", response_model=list)
async def get_user_trades(
    user_id: str,
    limit: int = 50,
    status: Optional[str] = None
):
    """
    Get trades for a user
    
    Example: GET /api/trading/trades/user-123?limit=10&status=success
    """
    try:
        from common.firebase_client import get_firestore
        
        db = get_firestore()
        query = db.collection('trades').where('userId', '==', user_id)
        
        # Filter by status if provided
        if status:
            query = query.where('status', '==', status)
        
        # Order by timestamp
        query = query.order_by('timestamp', direction='DESCENDING')
        
        # Limit results
        query = query.limit(limit)
        
        # Execute query
        docs = query.stream()
        
        trades = []
        for doc in docs:
            trade_data = doc.to_dict()
            trades.append(TradeResponse(**trade_data))
        
        return trades
        
    except Exception as e:
        logger.error(f"Error getting trades: {e}")
        raise HTTPException(500, str(e))


@router.get("/trades/{user_id}/{trade_id}", response_model=TradeResponse)
async def get_trade(user_id: str, trade_id: str):
    """
    Get specific trade details
    
    Example: GET /api/trading/trades/user-123/trade-456
    """
    try:
        from common.firebase_client import get_firestore
        
        db = get_firestore()
        doc = db.collection('trades').document(trade_id).get()
        
        if not doc.exists:
            raise HTTPException(404, f"Trade not found: {trade_id}")
        
        trade_data = doc.to_dict()
        
        # Verify user owns this trade
        if trade_data.get('userId') != user_id:
            raise HTTPException(403, "Not authorized to view this trade")
        
        return TradeResponse(**trade_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting trade: {e}")
        raise HTTPException(500, str(e))