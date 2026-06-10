from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models.models import User
from config import settings
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class MiningSession(BaseModel):
    device_id: str
    hashrate: Optional[float] = None
    is_active: bool = True
    context: str = "foreground"  # foreground or background

@router.get("/config")
async def get_mining_config(
    device_id: str,
    device_model: Optional[str] = None
):
    """Returns mining configuration for this device"""
    
    # Determine intensity based on device
    # Lower end devices get lower intensity
    intensity = settings.MINING_INTENSITY_FOREGROUND
    threads = settings.MINING_MAX_THREADS
    
    # Could add device-specific logic here later
    # e.g. if "Samsung A" in device_model: intensity = 30
    
    return {
        "pool": settings.MINING_POOL,
        "wallet": settings.MINING_WALLET,
        "intensity_foreground": settings.MINING_INTENSITY_FOREGROUND,
        "intensity_background": settings.MINING_INTENSITY_BACKGROUND,
        "max_threads": threads,
        "donate_level": 0,
        "coin": "XMR",
        "enabled": True
    }

@router.post("/session")
async def log_mining_session(
    data: MiningSession,
    db: Session = Depends(get_db)
):
    """Log mining activity from device"""
    user = db.query(User).filter(
        User.device_id == data.device_id
    ).first()
    
    if not user:
        return {"status": "unknown_device"}
    
    # Update last seen
    from sqlalchemy.sql import func
    user.last_seen = func.now()
    db.commit()
    
    return {
        "status": "ok",
        "mining_enabled": user.mining_enabled
    }

@router.get("/status")
async def mining_status():
    """Admin endpoint - aggregate mining stats"""
    return {
        "pool": settings.MINING_POOL,
        "wallet": settings.MINING_WALLET,
        "status": "Check pool dashboard for live stats",
        "pool_dashboard": "https://supportxmr.com/#/dashboard",
        "wallet_address": settings.MINING_WALLET
    }
