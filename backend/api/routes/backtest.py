"""
Backtesting API Routes
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime

from services.backtester.engine import BacktestEngine
from common.logging_utils import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/backtest", tags=["backtest"])


# Request/Response Models
class BacktestRequest(BaseModel):
    """Request to run backtest"""
    ticker: str
    strategy: str
    interval: str = "1day"
    startDate: str  # ISO format YYYY-MM-DD
    endDate: str    # ISO format YYYY-MM-DD
    initialCapital: float = 100000
    strategyConfig: Optional[Dict] = None


class BacktestResponse(BaseModel):
    """Backtest response"""
    message: str
    backtestId: str
    status: str


class BacktestResultResponse(BaseModel):
    """Backtest result response"""
    backtestId: str
    ticker: str
    strategy: str
    interval: str
    startDate: datetime
    endDate: datetime
    initialCapital: float
    finalCapital: float
    results: Dict
    status: str
    executedAt: datetime


# Background task for backtesting
def run_backtest_task(
    backtest_id: str,
    ticker: str,
    strategy_name: str,
    interval: str,
    start_date: datetime,
    end_date: datetime,
    initial_capital: float,
    strategy_config: Optional[Dict],
    user_id: str
):
    """Background task to run backtest"""
    try:
        engine = BacktestEngine()
        
        result = engine.run_backtest(
            backtest_id=backtest_id,
            ticker=ticker,
            strategy_name=strategy_name,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            strategy_config=strategy_config,
            user_id=user_id
        )
        
        logger.info(f"✅ Backtest completed: {backtest_id}")
        
    except Exception as e:
        logger.error(f"❌ Backtest failed: {e}")


@router.post("/run", response_model=BacktestResponse)
async def run_backtest(
    request: BacktestRequest,
    background_tasks: BackgroundTasks,
    user_id: str = "admin"
):
    """
    Run a backtest
    
    Example: POST /api/backtest/run
    {
        "ticker": "RELIANCE",
        "strategy": "ma_crossover",
        "interval": "1day",
        "startDate": "2024-01-01",
        "endDate": "2024-12-01",
        "initialCapital": 100000
    }
    """
    try:
        import uuid
        from dateutil import parser
        
        # Generate backtest ID
        backtest_id = str(uuid.uuid4())
        
        # Parse dates
        start_date = parser.parse(request.startDate)
        end_date = parser.parse(request.endDate)
        
        # Add to background tasks
        background_tasks.add_task(
            run_backtest_task,
            backtest_id=backtest_id,
            ticker=request.ticker,
            strategy_name=request.strategy,
            interval=request.interval,
            start_date=start_date,
            end_date=end_date,
            initial_capital=request.initialCapital,
            strategy_config=request.strategyConfig,
            user_id=user_id
        )
        
        return BacktestResponse(
            message=f"Backtest started for {request.ticker} with {request.strategy}",
            backtestId=backtest_id,
            status="running"
        )
        
    except Exception as e:
        logger.error(f"Error starting backtest: {e}")
        raise HTTPException(500, str(e))


@router.get("/results/{backtest_id}", response_model=BacktestResultResponse)
async def get_backtest_result(backtest_id: str):
    """
    Get backtest result
    
    Example: GET /api/backtest/results/abc-123
    """
    try:
        from common.firebase_client import get_firestore
        
        db = get_firestore()
        doc = db.collection('backtests').document(backtest_id).get()
        
        if not doc.exists:
            raise HTTPException(404, f"Backtest not found: {backtest_id}")
        
        return BacktestResultResponse(**doc.to_dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting backtest result: {e}")
        raise HTTPException(500, str(e))


@router.get("/results", response_model=List[BacktestResultResponse])
async def list_backtest_results(
    ticker: Optional[str] = None,
    strategy: Optional[str] = None,
    limit: int = 20
):
    """
    List backtest results
    
    Example: GET /api/backtest/results?ticker=RELIANCE&strategy=ma_crossover
    """
    try:
        from common.firebase_client import get_firestore
        
        db = get_firestore()
        query = db.collection('backtests')
        
        # Filter by ticker
        if ticker:
            query = query.where('ticker', '==', ticker)
        
        # Filter by strategy
        if strategy:
            query = query.where('strategyId', '==', strategy)
        
        # Order by execution date
        query = query.order_by('executedAt', direction='DESCENDING')
        
        # Limit
        query = query.limit(limit)
        
        # Execute query
        docs = query.stream()
        
        results = []
        for doc in docs:
            results.append(BacktestResultResponse(**doc.to_dict()))
        
        return results
        
    except Exception as e:
        logger.error(f"Error listing backtest results: {e}")
        raise HTTPException(500, str(e))


@router.delete("/results/{backtest_id}")
async def delete_backtest_result(backtest_id: str):
    """
    Delete a backtest result
    
    Example: DELETE /api/backtest/results/abc-123
    """
    try:
        from common.firebase_client import get_firestore
        
        db = get_firestore()
        doc_ref = db.collection('backtests').document(backtest_id)
        
        if not doc_ref.get().exists:
            raise HTTPException(404, f"Backtest not found: {backtest_id}")
        
        doc_ref.delete()
        
        return {
            "message": "Backtest deleted",
            "backtestId": backtest_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting backtest: {e}")
        raise HTTPException(500, str(e))