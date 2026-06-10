from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
import asyncio

scheduler = AsyncIOScheduler()

def start_scheduler():
    from services.match_sync import sync_matches, sync_live_scores
    
    # Sync all matches every 6 hours
    scheduler.add_job(
        sync_matches,
        IntervalTrigger(hours=6),
        id="sync_matches",
        replace_existing=True
    )
    
    # Sync live scores every 60 seconds
    scheduler.add_job(
        sync_live_scores,
        IntervalTrigger(seconds=60),
        id="sync_live_scores",
        replace_existing=True
    )
    
    scheduler.start()
    print("Scheduler started")

def stop_scheduler():
    scheduler.shutdown()
    print("Scheduler stopped")
