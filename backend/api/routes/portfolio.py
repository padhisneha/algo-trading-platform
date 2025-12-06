"""
Portfolio API Routes
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from services.portfolio_manager.engine import PortfolioManager
from services.portfolio_manager.position_tracker import PositionTracker
from common.logging_utils import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


# Response Models
class PortfolioResponse(BaseModel):
    """Portfolio summary response"""
    userId: str
    totalInvested: float
    currentValue: float
    cashAvailable: float
    totalPnL: float
    totalPnLPercent: float
    openPositions: int
    closedTrades: int
    winRate: float
    lastUpdated: datetime


class PositionResponse(BaseModel):
    """Position response"""
    positionId: str
    ticker: str
    quantity: int
    avgEntryPrice: float
    currentPrice: float
    currentValue: float
    unrealizedPnL: float
    unrealizedPnLPercent: float
    stopLoss: float
    target: float
    status: str
    entryDate: datetime


class ClosePositionRequest(BaseModel):
    """Request to close a position"""
    exitReason: str = "manual"
    exitPrice: Optional[float] = None


# Background task for monitoring
async def monitor_positions_task():
    """Background task to monitor all positions"""
    try:
        manager = PortfolioManager()
        await manager.monitor_all_positions()
    except Exception as e:
        logger.error(f"Error in monitor task: {e}")


@router.get("/{user_id}", response_model=PortfolioResponse)
async def get_portfolio(user_id: str):
    """
    Get portfolio summary for a user
    
    Example: GET /api/portfolio/user-123
    """
    try:
        manager = PortfolioManager()
        portfolio = manager.get_user_portfolio(user_id)
        
        if not portfolio:
            raise HTTPException(404, f"Portfolio not found for user: {user_id}")
        
        return PortfolioResponse(**portfolio.dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting portfolio: {e}")
        raise HTTPException(500, str(e))


@router.get("/{user_id}/positions", response_model=List[PositionResponse])
async def get_positions(user_id: str, status: str = "open"):
    """
    Get positions for a user
    
    Example: GET /api/portfolio/user-123/positions?status=open
    """
    try:
        manager = PortfolioManager()
        
        if status == "open":
            positions = manager.get_open_positions(user_id)
        else:
            # Get all positions and filter
            from common.firebase_client import get_firestore
            db = get_firestore()
            
            query = db.collection('portfolios').document(user_id)\
                .collection('positions').where('status', '==', status)
            
            docs = query.stream()
            
            from models.portfolio import Position
            positions = [Position(**doc.to_dict()) for doc in docs]
        
        # Update with current prices
        updated_positions = []
        for position in positions:
            if position.status == "open":
                position = manager.update_position_prices(position)
            updated_positions.append(PositionResponse(**position.dict()))
        
        return updated_positions
        
    except Exception as e:
        logger.error(f"Error getting positions: {e}")
        raise HTTPException(500, str(e))


@router.get("/{user_id}/positions/{position_id}")
async def get_position_detail(user_id: str, position_id: str):
    """
    Get detailed position information
    
    Example: GET /api/portfolio/user-123/positions/pos-456
    """
    try:
        tracker = PositionTracker()
        status = tracker.get_position_status(user_id, position_id)
        
        if not status:
            raise HTTPException(404, f"Position not found: {position_id}")
        
        return status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting position detail: {e}")
        raise HTTPException(500, str(e))


@router.post("/{user_id}/positions/{position_id}/close")
async def close_position(
    user_id: str,
    position_id: str,
    request: ClosePositionRequest,
    background_tasks: BackgroundTasks
):
    """
    Close a position manually
    
    Example: POST /api/portfolio/user-123/positions/pos-456/close
    {
        "exitReason": "manual",
        "exitPrice": 3500.50
    }
    """
    try:
        manager = PortfolioManager()
        
        # Queue position close as background task
        async def close_task():
            success = await manager.close_position(
                user_id=user_id,
                position_id=position_id,
                exit_reason=request.exitReason,
                exit_price=request.exitPrice
            )
            
            if not success:
                logger.error(f"Failed to close position {position_id}")
        
        background_tasks.add_task(close_task)
        
        return {
            "message": f"Position close initiated for {position_id}",
            "status": "queued"
        }
        
    except Exception as e:
        logger.error(f"Error closing position: {e}")
        raise HTTPException(500, str(e))


@router.post("/monitor")
async def trigger_position_monitoring(background_tasks: BackgroundTasks):
    """
    Manually trigger position monitoring
    
    Example: POST /api/portfolio/monitor
    """
    try:
        background_tasks.add_task(monitor_positions_task)
        
        return {
            "message": "Position monitoring started",
            "status": "running"
        }
        
    except Exception as e:
        logger.error(f"Error triggering monitoring: {e}")
        raise HTTPException(500, str(e))


@router.put("/{user_id}/refresh")
async def refresh_portfolio(user_id: str):
    """
    Refresh portfolio summary
    
    Example: PUT /api/portfolio/user-123/refresh
    """
    try:
        manager = PortfolioManager()
        await manager.update_portfolio_summary(user_id)
        
        return {
            "message": "Portfolio refreshed",
            "userId": user_id
        }
        
    except Exception as e:
        logger.error(f"Error refreshing portfolio: {e}")
        raise HTTPException(500, str(e))