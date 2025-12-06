"""
Data Fetcher API Routes
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from services.data_fetcher.service import DataFetcherService
from services.data_fetcher.file_manager import DataFileManager
from common.logging_utils import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/data", tags=["data"])


# Request/Response Models
class FetchRequest(BaseModel):
    """Request to fetch data"""
    ticker: Optional[str] = None
    interval: Optional[str] = None
    days: Optional[int] = None
    all: bool = False


class FetchResponse(BaseModel):
    """Response for fetch request"""
    message: str
    status: str
    ticker: Optional[str] = None
    interval: Optional[str] = None


class DataStatusResponse(BaseModel):
    """Data status response"""
    ticker: str
    intervals: dict
    lastUpdated: datetime


class FileInfoResponse(BaseModel):
    """File information response"""
    path: str
    interval: str
    ticker: str
    size_mb: float


# Background task for data fetching
async def fetch_data_task(
    ticker: Optional[str],
    interval: Optional[str],
    days: Optional[int],
    fetch_all: bool,
    use_mock: bool
):
    """Background task to fetch data"""
    try:
        service = DataFetcherService(use_mock=use_mock)
        
        if fetch_all:
            await service.fetch_all_tickers(interval=interval, duration_days=days)
        elif ticker:
            if interval:
                await service.fetch_ticker_data(ticker, interval, days)
            else:
                # Fetch all intervals for this ticker
                for intv in ['15min', '1hr', '1day']:
                    await service.fetch_ticker_data(ticker, intv, days)
        
        logger.info("✅ Background data fetch completed")
        
    except Exception as e:
        logger.error(f"❌ Background data fetch failed: {e}")


@router.post("/fetch", response_model=FetchResponse)
async def trigger_data_fetch(
    request: FetchRequest,
    background_tasks: BackgroundTasks,
    mock: bool = True
):
    """
    Trigger data fetch operation
    
    Examples:
        - Fetch single ticker: POST /api/data/fetch {"ticker": "RELIANCE", "interval": "1day"}
        - Fetch all tickers: POST /api/data/fetch {"all": true}
    """
    try:
        if not request.all and not request.ticker:
            raise HTTPException(400, "Either 'ticker' or 'all' must be specified")
        
        # Add to background tasks
        background_tasks.add_task(
            fetch_data_task,
            ticker=request.ticker,
            interval=request.interval,
            days=request.days,
            fetch_all=request.all,
            use_mock=mock
        )
        
        message = "All tickers" if request.all else f"{request.ticker}"
        
        return FetchResponse(
            message=f"Data fetch started for {message}",
            status="running",
            ticker=request.ticker,
            interval=request.interval
        )
        
    except Exception as e:
        logger.error(f"Error triggering data fetch: {e}")
        raise HTTPException(500, str(e))


@router.get("/status/{ticker}", response_model=DataStatusResponse)
async def get_data_status(ticker: str):
    """
    Get data fetch status for a ticker
    
    Example: GET /api/data/status/RELIANCE
    """
    try:
        service = DataFetcherService()
        status = service.get_ticker_status(ticker)
        
        if not status:
            raise HTTPException(404, f"No status found for ticker: {ticker}")
        
        return DataStatusResponse(**status)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(500, str(e))


@router.get("/files", response_model=List[FileInfoResponse])
async def list_data_files(interval: Optional[str] = None):
    """
    List all data files
    
    Example: GET /api/data/files?interval=1day
    """
    try:
        file_manager = DataFileManager()
        files = file_manager.list_all_files()
        
        # Filter by interval if specified
        if interval:
            files = [f for f in files if f['interval'] == interval]
        
        return [FileInfoResponse(**f) for f in files]
        
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        raise HTTPException(500, str(e))


@router.get("/files/{ticker}/{interval}")
async def get_ticker_data(ticker: str, interval: str):
    """
    Get raw data for a specific ticker and interval
    
    Example: GET /api/data/files/RELIANCE/1day
    """
    try:
        file_manager = DataFileManager()
        data = file_manager.read_data(ticker, interval)
        
        if not data:
            raise HTTPException(404, f"No data found for {ticker} {interval}")
        
        return data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading data: {e}")
        raise HTTPException(500, str(e))


@router.delete("/files/{ticker}/{interval}")
async def delete_ticker_data(ticker: str, interval: str):
    """
    Delete data file for a specific ticker and interval
    
    Example: DELETE /api/data/files/RELIANCE/1day
    """
    try:
        file_manager = DataFileManager()
        file_path = file_manager._get_file_path(ticker, interval)
        
        if not file_path.exists():
            raise HTTPException(404, f"No data file found for {ticker} {interval}")
        
        file_path.unlink()
        
        return {
            "message": f"Deleted data for {ticker} {interval}",
            "ticker": ticker,
            "interval": interval
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting data: {e}")
        raise HTTPException(500, str(e))