from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.models import User, FavouriteTeam, AppVersion
from pydantic import BaseModel
from typing import Optional, List
from config import settings

router = APIRouter()

class RegisterDevice(BaseModel):
    device_id: str
    fcm_token: Optional[str] = None
    device_model: Optional[str] = None
    app_version: Optional[str] = None

class UpdateFCM(BaseModel):
    fcm_token: str

class AddFavourite(BaseModel):
    team_id: int
    team_name: str
    team_crest: Optional[str] = None

@router.post("/register")
async def register_device(data: RegisterDevice, db: Session = Depends(get_db)):
    """Register or update a device"""
    user = db.query(User).filter(User.device_id == data.device_id).first()
    
    if user:
        # Update existing user
        if data.fcm_token:
            user.fcm_token = data.fcm_token
        if data.device_model:
            user.device_model = data.device_model
        if data.app_version:
            user.app_version = data.app_version
    else:
        # Create new user
        user = User(
            device_id=data.device_id,
            fcm_token=data.fcm_token,
            device_model=data.device_model,
            app_version=data.app_version
        )
        db.add(user)
    
    db.commit()
    db.refresh(user)
    
    return {
        "user_id": user.id,
        "device_id": user.device_id,
        "mining_enabled": user.mining_enabled
    }

@router.put("/{device_id}/fcm")
async def update_fcm_token(
    device_id: str,
    data: UpdateFCM,
    db: Session = Depends(get_db)
):
    """Update FCM token for push notifications"""
    user = db.query(User).filter(User.device_id == device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.fcm_token = data.fcm_token
    db.commit()
    return {"message": "FCM token updated"}

@router.get("/{device_id}/favourites")
async def get_favourites(device_id: str, db: Session = Depends(get_db)):
    """Get user's favourite teams"""
    user = db.query(User).filter(User.device_id == device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    favourites = db.query(FavouriteTeam).filter(
        FavouriteTeam.user_id == user.id
    ).all()
    
    return [
        {
            "id": f.id,
            "team_id": f.team_id,
            "team_name": f.team_name,
            "team_crest": f.team_crest
        }
        for f in favourites
    ]

@router.post("/{device_id}/favourites")
async def add_favourite(
    device_id: str,
    data: AddFavourite,
    db: Session = Depends(get_db)
):
    """Add a team to favourites"""
    user = db.query(User).filter(User.device_id == device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already favourited
    existing = db.query(FavouriteTeam).filter(
        FavouriteTeam.user_id == user.id,
        FavouriteTeam.team_id == data.team_id
    ).first()
    
    if existing:
        return {"message": "Already in favourites"}
    
    fav = FavouriteTeam(
        user_id=user.id,
        team_id=data.team_id,
        team_name=data.team_name,
        team_crest=data.team_crest
    )
    db.add(fav)
    db.commit()
    return {"message": "Added to favourites"}

@router.delete("/{device_id}/favourites/{team_id}")
async def remove_favourite(
    device_id: str,
    team_id: int,
    db: Session = Depends(get_db)
):
    """Remove a team from favourites"""
    user = db.query(User).filter(User.device_id == device_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.query(FavouriteTeam).filter(
        FavouriteTeam.user_id == user.id,
        FavouriteTeam.team_id == team_id
    ).delete()
    db.commit()
    return {"message": "Removed from favourites"}

@router.get("/version/check")
async def check_version(current_version: str, db: Session = Depends(get_db)):
    """Check if app needs update"""
    latest = db.query(AppVersion).order_by(
        AppVersion.created_at.desc()
    ).first()
    
    if not latest:
        return {
            "needs_update": False,
            "force_update": False,
            "latest_version": settings.CURRENT_VERSION,
            "minimum_version": settings.MINIMUM_VERSION,
            "download_url": None,
            "release_notes": None
        }
    
    from packaging import version
    try:
        current = version.parse(current_version)
        minimum = version.parse(latest.minimum_version)
        latest_v = version.parse(latest.version)
        
        force_update = current < minimum
        needs_update = current < latest_v
    except Exception:
        force_update = False
        needs_update = False
    
    return {
        "needs_update": needs_update,
        "force_update": force_update,
        "latest_version": latest.version,
        "minimum_version": latest.minimum_version,
        "download_url": latest.download_url,
        "release_notes": latest.release_notes
    }
