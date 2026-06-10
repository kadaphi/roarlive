from sqlalchemy import Column, String, Integer, Boolean, DateTime, Float, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    device_id = Column(String, unique=True, nullable=False)
    fcm_token = Column(String, nullable=True)
    device_type = Column(String, default="android")
    device_model = Column(String, nullable=True)
    app_version = Column(String, nullable=True)
    mining_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    last_seen = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    favourites = relationship("FavouriteTeam", back_populates="user")
    predictions = relationship("Prediction", back_populates="user")
    watch_sessions = relationship("WatchSession", back_populates="user")

class FavouriteTeam(Base):
    __tablename__ = "favourite_teams"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    team_id = Column(Integer, nullable=False)
    team_name = Column(String, nullable=False)
    team_crest = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    
    user = relationship("User", back_populates="favourites")

class Match(Base):
    __tablename__ = "matches"
    
    id = Column(Integer, primary_key=True)
    competition_id = Column(Integer, nullable=True)
    competition_name = Column(String, nullable=True)
    competition_emblem = Column(String, nullable=True)
    home_team_id = Column(Integer, nullable=True)
    home_team_name = Column(String, nullable=False)
    home_team_crest = Column(String, nullable=True)
    away_team_id = Column(Integer, nullable=True)
    away_team_name = Column(String, nullable=False)
    away_team_crest = Column(String, nullable=True)
    status = Column(String, nullable=False)
    utc_date = Column(DateTime, nullable=False)
    home_score = Column(Integer, nullable=True)
    away_score = Column(Integer, nullable=True)
    minute = Column(Integer, nullable=True)
    stage = Column(String, nullable=True)
    group = Column(String, nullable=True)
    last_updated = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    streams = relationship("Stream", back_populates="match")
    predictions = relationship("Prediction", back_populates="match")

class Stream(Base):
    __tablename__ = "streams"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    source_name = Column(String, nullable=False)
    stream_url = Column(String, nullable=False)
    quality = Column(String, default="HD")
    is_active = Column(Boolean, default=True)
    report_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    last_checked = Column(DateTime, server_default=func.now())
    
    match = relationship("Match", back_populates="streams")

class Prediction(Base):
    __tablename__ = "predictions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)
    home_score = Column(Integer, nullable=False)
    away_score = Column(Integer, nullable=False)
    points = Column(Integer, default=0)
    is_settled = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    
    user = relationship("User", back_populates="predictions")
    match = relationship("Match", back_populates="predictions")

class WatchSession(Base):
    __tablename__ = "watch_sessions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    match_id = Column(Integer, nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, server_default=func.now())
    ended_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, default=0)
    
    user = relationship("User", back_populates="watch_sessions")

class WatchPartyRoom(Base):
    __tablename__ = "watch_party_rooms"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    match_id = Column(Integer, nullable=False)
    match_name = Column(String, nullable=False)
    created_by = Column(String, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    participant_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

class AppVersion(Base):
    __tablename__ = "app_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    version = Column(String, nullable=False)
    minimum_version = Column(String, nullable=False)
    release_notes = Column(Text, nullable=True)
    download_url = Column(String, nullable=True)
    is_force_update = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
