"""
Scanner API Routes
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from services.scanner.engine import ScannerEngine
from common.logging_utils import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/scanner", tags=["scanner"])


# Request/Response Models
class ScanRequest(BaseModel):
    """Request to run scan"""
    ticker: Optional[str] = None
    interval: str = "1day"
    strategy: Optional[str] = None
    all: bool = False


class ScanResponse(BaseModel):
    """Response for scan request"""
    message: str
    status: str
    ticker: Optional[str] = None
    strategy: Optional[str] = None


class SignalResponse(BaseModel):
    """Signal response"""
    signalId: str
    ticker: str
    type: str
    price: float
    target: float
    stopLoss: float
    confidence: int
    riskScore: int
    strategyId: str
    reasoning: str
    generatedAt: datetime
    expiresAt: datetime
    status: str


class StrategyInfo(BaseModel):
    """Strategy information"""
    name: str
    description: str


# Background task for scanning
def scan_task(
    ticker: Optional[str],
    interval: str,
    strategy: Optional[str],
    scan_all: bool
):
    """Background task to run scans"""
    try:
        scanner = ScannerEngine()
        
        if scan_all:
            strategies = [strategy] if strategy else None
            scanner.scan_all_tickers(interval=interval, strategies=strategies)
        elif ticker:
            strategy_name = strategy or scanner.strategy_loader.list_strategies()[0]
            scanner.scan_ticker(ticker, interval, strategy_name)
        
        logger.info("✅ Background scan completed")
        
    except Exception as e:
        logger.error(f"❌ Background scan failed: {e}")


@router.post("/scan", response_model=ScanResponse)
async def trigger_scan(
    request: ScanRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger strategy scan
    
    Examples:
        - Scan single ticker: POST /api/scanner/scan {"ticker": "RELIANCE", "interval": "1day"}
        - Scan all tickers: POST /api/scanner/scan {"all": true, "interval": "1day"}
    """
    try:
        if not request.all and not request.ticker:
            raise HTTPException(400, "Either 'ticker' or 'all' must be specified")
        
        # Add to background tasks
        background_tasks.add_task(
            scan_task,
            ticker=request.ticker,
            interval=request.interval,
            strategy=request.strategy,
            scan_all=request.all
        )
        
        message = "All tickers" if request.all else f"{request.ticker}"
        
        return ScanResponse(
            message=f"Scan started for {message}",
            status="running",
            ticker=request.ticker,
            strategy=request.strategy
        )
        
    except Exception as e:
        logger.error(f"Error triggering scan: {e}")
        raise HTTPException(500, str(e))


@router.get("/strategies", response_model=List[str])
async def list_strategies():
    """
    List all available strategies
    
    Example: GET /api/scanner/strategies
    """
    try:
        scanner = ScannerEngine()
        strategies = scanner.strategy_loader.list_strategies()
        
        return strategies
        
    except Exception as e:
        logger.error(f"Error listing strategies: {e}")
        raise HTTPException(500, str(e))


@router.get("/signals", response_model=List[SignalResponse])
async def get_signals(
    ticker: Optional[str] = None,
    status: str = "pending",
    limit: int = 50
):
    """
    Get signals from Firebase
    
    Examples:
        - All pending signals: GET /api/scanner/signals
        - Signals for ticker: GET /api/scanner/signals?ticker=RELIANCE
    """
    try:
        scanner = ScannerEngine()
        
        # Get signals from Firebase
        query = scanner.db.collection('signals')
        
        # Filter by status
        if status:
            query = query.where('status', '==', status)
        
        # Filter by ticker
        if ticker:
            query = query.where('ticker', '==', ticker)
        
        # Order by generated date (newest first)
        query = query.order_by('generatedAt', direction='DESCENDING')
        
        # Limit results
        query = query.limit(limit)
        
        # Execute query
        docs = query.stream()
        
        signals = []
        for doc in docs:
            data = doc.to_dict()
            signals.append(SignalResponse(**data))
        
        return signals
        
    except Exception as e:
        logger.error(f"Error getting signals: {e}")
        raise HTTPException(500, str(e))


@router.get("/signals/{signal_id}", response_model=SignalResponse)
async def get_signal(signal_id: str):
    """
    Get specific signal by ID
    
    Example: GET /api/scanner/signals/abc-123-def
    """
    try:
        scanner = ScannerEngine()
        
        doc = scanner.db.collection('signals').document(signal_id).get()
        
        if not doc.exists:
            raise HTTPException(404, f"Signal not found: {signal_id}")
        
        return SignalResponse(**doc.to_dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting signal: {e}")
        raise HTTPException(500, str(e))


@router.put("/signals/{signal_id}/status")
async def update_signal_status(signal_id: str, status: str):
    """
    Update signal status
    
    Example: PUT /api/scanner/signals/abc-123-def/status?status=executed
    """
    try:
        valid_statuses = ['pending', 'executed', 'expired', 'rejected', 'cancelled']
        
        if status not in valid_statuses:
            raise HTTPException(400, f"Invalid status. Must be one of: {valid_statuses}")
        
        scanner = ScannerEngine()
        doc_ref = scanner.db.collection('signals').document(signal_id)
        
        # Check if signal exists
        if not doc_ref.get().exists:
            raise HTTPException(404, f"Signal not found: {signal_id}")
        
        # Update status
        doc_ref.update({
            'status': status,
            'updatedAt': datetime.now()
        })
        
        return {
            "message": f"Signal status updated to {status}",
            "signalId": signal_id,
            "status": status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating signal: {e}")
        raise HTTPException(500, str(e))


@router.delete("/signals/{signal_id}")
async def delete_signal(signal_id: str):
    """
    Delete a signal
    
    Example: DELETE /api/scanner/signals/abc-123-def
    """
    try:
        scanner = ScannerEngine()
        doc_ref = scanner.db.collection('signals').document(signal_id)
        
        # Check if signal exists
        if not doc_ref.get().exists:
            raise HTTPException(404, f"Signal not found: {signal_id}")
        
        # Delete signal
        doc_ref.delete()
        
        return {
            "message": "Signal deleted",
            "signalId": signal_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting signal: {e}")
        raise HTTPException(500, str(e))