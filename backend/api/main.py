"""
FastAPI application entry point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from common.config import get_settings
from common.firebase_client import initialize_firebase
from common.logging_utils import setup_logging, get_logger

# Import routes
from api.routes import data, scanner, trading, portfolio, backtest

# Import scheduler
from scheduler.app import start_scheduler, stop_scheduler

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    debug=settings.DEBUG,
    description="Algorithmic Trading Platform API"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(data.router)
app.include_router(scanner.router)
app.include_router(trading.router)
app.include_router(portfolio.router)
app.include_router(backtest.router)

# Global scheduler reference
scheduler = None


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global scheduler
    
    logger.info("🚀 Starting Algo Trading Platform API")
    
    # Initialize Firebase
    try:
        initialize_firebase()
        logger.info("✅ Firebase initialized")
    except Exception as e:
        logger.error(f"❌ Firebase initialization failed: {e}")
        logger.warning("⚠️ API running without Firebase connection")
    
    # Start scheduler
    try:
        scheduler = start_scheduler()
        logger.info("✅ Scheduler started")
    except Exception as e:
        logger.error(f"❌ Scheduler start failed: {e}")
    
    logger.info("✅ API server ready")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down API server")
    
    # Stop scheduler
    if scheduler:
        stop_scheduler()


@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "message": "Algo Trading Platform API",
        "version": settings.API_VERSION,
        "status": "running",
        "environment": settings.ENV,
        "scheduler": "active" if scheduler and scheduler.running else "inactive",
        "endpoints": {
            "docs": "/docs",
            "data": "/api/data",
            "scanner": "/api/scanner",
            "trading": "/api/trading",
            "portfolio": "/api/portfolio",
            "backtest": "/api/backtest"
        }
    }


@app.get("/health")
def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "api": "running",
            "firebase": "connected",
            "scheduler": "running" if scheduler and scheduler.running else "stopped"
        }
    }


@app.get("/api/scheduler/jobs")
def get_scheduled_jobs():
    """Get list of scheduled jobs"""
    from scheduler.app import list_jobs
    return {"jobs": list_jobs()}


def main():
    """Entry point for running the API"""
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )


if __name__ == "__main__":
    main()