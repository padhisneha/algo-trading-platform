"""
Scheduler Application - Manages background jobs
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from scheduler.jobs import (
    fetch_15min_data,
    fetch_1hr_data,
    fetch_daily_data,
    run_strategy_scans,
    monitor_open_positions,
    cleanup_expired_signals,
    update_all_portfolios,
    market_open_setup,
    market_close_cleanup
)
from common.logging_utils import get_logger

logger = get_logger(__name__)

# Indian timezone
IST = pytz.timezone('Asia/Kolkata')

# Create scheduler
scheduler = BackgroundScheduler(timezone=IST)


def start_scheduler():
    """Initialize and start all scheduled jobs"""
    
    logger.info("🕐 Setting up scheduled jobs...")
    
    # Market open setup (9:00 AM on trading days)
    scheduler.add_job(
        market_open_setup,
        CronTrigger(hour=9, minute=0, day_of_week='mon-fri', timezone=IST),
        id='market_open',
        name='Market Open Setup',
        replace_existing=True
    )
    
    # Fetch 15-minute data (every 15 minutes during market hours)
    scheduler.add_job(
        fetch_15min_data,
        CronTrigger(minute='*/15', hour='9-15', day_of_week='mon-fri', timezone=IST),
        id='fetch_15min',
        name='Fetch 15-min Data',
        replace_existing=True
    )
    
    # Fetch 1-hour data (every hour during market hours)
    scheduler.add_job(
        fetch_1hr_data,
        CronTrigger(minute=0, hour='9-15', day_of_week='mon-fri', timezone=IST),
        id='fetch_1hr',
        name='Fetch 1-hour Data',
        replace_existing=True
    )
    
    # Fetch daily data (after market close)
    scheduler.add_job(
        fetch_daily_data,
        CronTrigger(minute=45, hour=15, day_of_week='mon-fri', timezone=IST),
        id='fetch_daily',
        name='Fetch Daily Data',
        replace_existing=True
    )
    
    # Run strategy scans (every 30 minutes during market hours)
    scheduler.add_job(
        run_strategy_scans,
        CronTrigger(minute='*/30', hour='9-15', day_of_week='mon-fri', timezone=IST),
        id='strategy_scans',
        name='Run Strategy Scans',
        replace_existing=True
    )
    
    # Monitor positions (every 2 minutes during market hours)
    scheduler.add_job(
        monitor_open_positions,
        CronTrigger(minute='*/2', hour='9-15', day_of_week='mon-fri', timezone=IST),
        id='monitor_positions',
        name='Monitor Open Positions',
        replace_existing=True
    )
    
    # Cleanup expired signals (every hour)
    scheduler.add_job(
        cleanup_expired_signals,
        CronTrigger(minute=0, hour='*', timezone=IST),
        id='cleanup_signals',
        name='Cleanup Expired Signals',
        replace_existing=True
    )
    
    # Update portfolios (every 15 minutes during market hours)
    scheduler.add_job(
        update_all_portfolios,
        CronTrigger(minute='*/15', hour='9-15', day_of_week='mon-fri', timezone=IST),
        id='update_portfolios',
        name='Update All Portfolios',
        replace_existing=True
    )
    
    # Market close cleanup (4:00 PM on trading days)
    scheduler.add_job(
        market_close_cleanup,
        CronTrigger(hour=16, minute=0, day_of_week='mon-fri', timezone=IST),
        id='market_close',
        name='Market Close Cleanup',
        replace_existing=True
    )
    
    # Start the scheduler
    scheduler.start()
    
    logger.info("✅ Scheduler started with following jobs:")
    for job in scheduler.get_jobs():
        logger.info(f"  - {job.name} (ID: {job.id})")
    
    return scheduler


def stop_scheduler():
    """Gracefully shutdown scheduler"""
    logger.info("🛑 Stopping scheduler...")
    scheduler.shutdown()
    logger.info("✅ Scheduler stopped")


def list_jobs():
    """List all scheduled jobs"""
    jobs = scheduler.get_jobs()
    
    job_info = []
    for job in jobs:
        job_info.append({
            'id': job.id,
            'name': job.name,
            'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
            'trigger': str(job.trigger)
        })
    
    return job_info