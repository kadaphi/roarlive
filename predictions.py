from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.models import Prediction, Match, User
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class SubmitPrediction(BaseModel):
    device_id: str
    match_id: int
    home_score: int
    away_score: int

@router.post("/submit")
async def submit_prediction(
    data: SubmitPrediction,
    db: Session = Depends(get_db)
):
    """Submit a match prediction"""
    user = db.query(User).filter(User.device_id == data.device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    match = db.query(Match).filter(Match.id == data.match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Can't predict a match that already started
    if match.status not in ["TIMED", "SCHEDULED"]:
        raise HTTPException(
            status_code=400,
            detail="Cannot predict a match that has already started"
        )
    
    # Check if already predicted
    existing = db.query(Prediction).filter(
        Prediction.user_id == user.id,
        Prediction.match_id == data.match_id
    ).first()
    
    if existing:
        # Update prediction
        existing.home_score = data.home_score
        existing.away_score = data.away_score
        db.commit()
        return {"message": "Prediction updated"}
    
    prediction = Prediction(
        user_id=user.id,
        match_id=data.match_id,
        home_score=data.home_score,
        away_score=data.away_score
    )
    db.add(prediction)
    db.commit()
    
    return {"message": "Prediction submitted"}

@router.get("/leaderboard")
async def get_leaderboard(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Get top predictors leaderboard"""
    from sqlalchemy import func
    
    results = db.query(
        User.device_id,
        func.sum(Prediction.points).label("total_points"),
        func.count(Prediction.id).label("total_predictions")
    ).join(
        Prediction, User.id == Prediction.user_id
    ).filter(
        Prediction.is_settled == True
    ).group_by(
        User.device_id
    ).order_by(
        func.sum(Prediction.points).desc()
    ).limit(limit).all()
    
    return [
        {
            "rank": i + 1,
            "device_id": r.device_id[:8] + "****",  # Partial for privacy
            "points": r.total_points or 0,
            "predictions": r.total_predictions
        }
        for i, r in enumerate(results)
    ]

@router.get("/{device_id}")
async def get_user_predictions(
    device_id: str,
    db: Session = Depends(get_db)
):
    """Get predictions for a specific user"""
    user = db.query(User).filter(User.device_id == device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    predictions = db.query(Prediction).filter(
        Prediction.user_id == user.id
    ).all()
    
    return [
        {
            "id": p.id,
            "match_id": p.match_id,
            "home_score": p.home_score,
            "away_score": p.away_score,
            "points": p.points,
            "is_settled": p.is_settled
        }
        for p in predictions
    ]

@router.post("/settle/{match_id}")
async def settle_predictions(
    match_id: int,
    db: Session = Depends(get_db)
):
    """Settle predictions for a completed match (called by scheduler)"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match or match.status != "FINISHED":
        raise HTTPException(status_code=400, detail="Match not finished")
    
    predictions = db.query(Prediction).filter(
        Prediction.match_id == match_id,
        Prediction.is_settled == False
    ).all()
    
    for p in predictions:
        points = 0
        
        # Exact score = 5 points
        if p.home_score == match.home_score and p.away_score == match.away_score:
            points = 5
        # Correct result (win/draw/loss) = 2 points
        elif (
            (p.home_score > p.away_score and match.home_score > match.away_score) or
            (p.home_score < p.away_score and match.home_score < match.away_score) or
            (p.home_score == p.away_score and match.home_score == match.away_score)
        ):
            points = 2
        
        p.points = points
        p.is_settled = True
    
    db.commit()
    return {"message": f"Settled {len(predictions)} predictions"}
