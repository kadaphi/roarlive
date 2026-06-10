from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.models import User, FavouriteTeam, Match
from services.firebase import FirebaseService
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()
firebase = FirebaseService()

class NotificationPayload(BaseModel):
    device_id: str
    title: str
    body: str
    data: Optional[dict] = None

class MatchAlarm(BaseModel):
    device_id: str
    match_id: int

@router.post("/send")
async def send_notification(
    payload: NotificationPayload,
    db: Session = Depends(get_db)
):
    """Send notification to a specific device"""
    user = db.query(User).filter(
        User.device_id == payload.device_id
    ).first()
    
    if not user or not user.fcm_token:
        raise HTTPException(status_code=404, detail="Device not found or no FCM token")
    
    result = await firebase.send_notification(
        token=user.fcm_token,
        title=payload.title,
        body=payload.body,
        data=payload.data
    )
    
    return {"status": "sent", "result": result}

@router.post("/goal")
async def notify_goal(
    match_id: int,
    scoring_team: str,
    home_score: int,
    away_score: int,
    db: Session = Depends(get_db)
):
    """Send goal notification to fans of teams playing"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Find users who follow either team
    home_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.home_team_id
    ).all()
    
    away_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.away_team_id
    ).all()
    
    all_fans = {u.id: u for u in home_fans + away_fans}.values()
    tokens = [u.fcm_token for u in all_fans if u.fcm_token]
    
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title=f"⚽ GOAL! {scoring_team}",
            body=f"{match.home_team_name} {home_score} - {away_score} {match.away_team_name}",
            data={
                "type": "goal",
                "match_id": str(match_id),
                "home_score": str(home_score),
                "away_score": str(away_score)
            }
        )
    
    return {"status": "sent", "recipients": len(tokens)}

@router.post("/match-start")
async def notify_match_start(
    match_id: int,
    db: Session = Depends(get_db)
):
    """Notify fans when their team's match starts"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    home_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.home_team_id
    ).all()
    
    away_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.away_team_id
    ).all()
    
    all_fans = {u.id: u for u in home_fans + away_fans}.values()
    tokens = [u.fcm_token for u in all_fans if u.fcm_token]
    
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title=f"🔴 LIVE NOW",
            body=f"{match.home_team_name} vs {match.away_team_name} has kicked off!",
            data={
                "type": "match_start",
                "match_id": str(match_id)
            }
        )
    
    return {"status": "sent", "recipients": len(tokens)}

@router.post("/halftime")
async def notify_halftime(
    match_id: int,
    db: Session = Depends(get_db)
):
    """Send halftime score notification"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    home_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.home_team_id
    ).all()
    away_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.away_team_id
    ).all()
    
    all_fans = {u.id: u for u in home_fans + away_fans}.values()
    tokens = [u.fcm_token for u in all_fans if u.fcm_token]
    
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title=f"⏸ Half Time",
            body=f"{match.home_team_name} {match.home_score} - {match.away_score} {match.away_team_name}",
            data={
                "type": "halftime",
                "match_id": str(match_id)
            }
        )
    
    return {"status": "sent", "recipients": len(tokens)}

@router.post("/fulltime")
async def notify_fulltime(
    match_id: int,
    db: Session = Depends(get_db)
):
    """Send full time notification"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    home_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.home_team_id
    ).all()
    away_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.away_team_id
    ).all()
    
    all_fans = {u.id: u for u in home_fans + away_fans}.values()
    tokens = [u.fcm_token for u in all_fans if u.fcm_token]
    
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title=f"🏁 Full Time",
            body=f"{match.home_team_name} {match.home_score} - {match.away_score} {match.away_team_name}",
            data={
                "type": "fulltime",
                "match_id": str(match_id)
            }
        )
    
    return {"status": "sent", "recipients": len(tokens)}
