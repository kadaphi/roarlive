from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
from models.models import Stream, Match
from scrapers.stream_scraper import StreamScraper
from services.cache import CacheService
import json

router = APIRouter()
scraper = StreamScraper()
cache = CacheService()

@router.get("/{match_id}")
async def get_streams(
    match_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Get available streams for a match"""
    cache_key = f"streams_{match_id}"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # Check DB first
    streams = db.query(Stream).filter(
        Stream.match_id == match_id,
        Stream.is_active == True,
        Stream.report_count < 5
    ).all()
    
    if streams:
        result = [format_stream(s) for s in streams]
        cache.set(cache_key, json.dumps(result), ex=120)
        return result
    
    # Scrape fresh streams
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    scraped = await scraper.get_streams(
        match.home_team_name,
        match.away_team_name
    )
    
    # Save to DB
    for s in scraped:
        stream = Stream(
            match_id=match_id,
            source_name=s["source"],
            stream_url=s["url"],
            quality=s.get("quality", "HD")
        )
        db.add(stream)
    db.commit()
    
    result = scraped
    cache.set(cache_key, json.dumps(result), ex=120)
    return result

@router.post("/{match_id}/report")
async def report_stream(
    match_id: int,
    stream_id: int,
    db: Session = Depends(get_db)
):
    """Report a broken stream"""
    stream = db.query(Stream).filter(
        Stream.id == stream_id,
        Stream.match_id == match_id
    ).first()
    
    if not stream:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    stream.report_count += 1
    if stream.report_count >= 5:
        stream.is_active = False
    
    db.commit()
    
    # Clear cache
    cache.delete(f"streams_{match_id}")
    
    return {"message": "Stream reported, thank you"}

@router.get("/{match_id}/refresh")
async def refresh_streams(
    match_id: int,
    db: Session = Depends(get_db)
):
    """Force refresh streams for a match"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Deactivate old streams
    db.query(Stream).filter(Stream.match_id == match_id).update(
        {"is_active": False}
    )
    db.commit()
    
    # Clear cache
    cache.delete(f"streams_{match_id}")
    
    # Scrape fresh
    scraped = await scraper.get_streams(
        match.home_team_name,
        match.away_team_name
    )
    
    for s in scraped:
        stream = Stream(
            match_id=match_id,
            source_name=s["source"],
            stream_url=s["url"],
            quality=s.get("quality", "HD")
        )
        db.add(stream)
    db.commit()
    
    return scraped

def format_stream(stream: Stream):
    return {
        "id": stream.id,
        "source": stream.source_name,
        "url": stream.stream_url,
        "quality": stream.quality,
        "report_count": stream.report_count
    }
