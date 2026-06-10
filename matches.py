from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from models.models import Match, FavouriteTeam, User
from services.football_api import FootballAPIService
from services.cache import CacheService
from typing import Optional
import json

router = APIRouter()
football_api = FootballAPIService()
cache = CacheService()

@router.get("/live")
async def get_live_matches(db: Session = Depends(get_db)):
    """Get all currently live matches"""
    cached = cache.get("live_matches")
    if cached:
        return json.loads(cached)
    
    matches = db.query(Match).filter(
        Match.status.in_(["IN_PLAY", "PAUSED", "HALFTIME"])
    ).all()
    
    result = [format_match(m) for m in matches]
    cache.set("live_matches", json.dumps(result), ex=30)
    return result

@router.get("/today")
async def get_today_matches(db: Session = Depends(get_db)):
    """Get all matches scheduled for today"""
    cached = cache.get("today_matches")
    if cached:
        return json.loads(cached)
    
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).date()
    
    matches = db.query(Match).filter(
        Match.utc_date >= datetime.combine(today, datetime.min.time()),
        Match.utc_date < datetime.combine(today, datetime.max.time())
    ).order_by(Match.utc_date).all()
    
    result = [format_match(m) for m in matches]
    cache.set("today_matches", json.dumps(result), ex=60)
    return result

@router.get("/upcoming")
async def get_upcoming_matches(
    days: int = Query(default=3, le=7),
    db: Session = Depends(get_db)
):
    """Get upcoming matches for next X days"""
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    until = now + timedelta(days=days)
    
    matches = db.query(Match).filter(
        Match.utc_date >= now,
        Match.utc_date <= until,
        Match.status == "TIMED"
    ).order_by(Match.utc_date).all()
    
    return [format_match(m) for m in matches]

@router.get("/search")
async def search_matches(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db)
):
    """Search matches by team name or competition"""
    matches = db.query(Match).filter(
        (Match.home_team_name.ilike(f"%{q}%")) |
        (Match.away_team_name.ilike(f"%{q}%")) |
        (Match.competition_name.ilike(f"%{q}%"))
    ).limit(20).all()
    
    return [format_match(m) for m in matches]

@router.get("/{match_id}")
async def get_match_detail(match_id: int, db: Session = Depends(get_db)):
    """Get detailed match info"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return format_match(match, detailed=True)

@router.get("/team/{team_id}")
async def get_team_matches(
    team_id: int,
    db: Session = Depends(get_db)
):
    """Get matches for a specific team"""
    matches = db.query(Match).filter(
        (Match.home_team_id == team_id) | (Match.away_team_id == team_id)
    ).order_by(Match.utc_date.desc()).limit(20).all()
    
    return [format_match(m) for m in matches]

def format_match(match: Match, detailed: bool = False):
    data = {
        "id": match.id,
        "competition": {
            "id": match.competition_id,
            "name": match.competition_name,
            "emblem": match.competition_emblem
        },
        "home_team": {
            "id": match.home_team_id,
            "name": match.home_team_name,
            "crest": match.home_team_crest
        },
        "away_team": {
            "id": match.away_team_id,
            "name": match.away_team_name,
            "crest": match.away_team_crest
        },
        "status": match.status,
        "utc_date": match.utc_date.isoformat() if match.utc_date else None,
        "score": {
            "home": match.home_score,
            "away": match.away_score
        },
        "minute": match.minute,
        "stage": match.stage,
        "group": match.group
    }
    return data
