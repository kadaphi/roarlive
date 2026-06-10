from services.football_api import FootballAPIService
from database import SessionLocal
from models.models import Match, User, FavouriteTeam
from services.firebase import FirebaseService
from datetime import datetime

football_api = FootballAPIService()
firebase = FirebaseService()

async def sync_matches():
    """Sync today's and upcoming matches from football API"""
    print("Syncing matches...")
    db = SessionLocal()
    
    try:
        # Get today's matches
        today_matches = await football_api.get_today_matches()
        
        # Get upcoming matches
        upcoming = await football_api.get_upcoming_matches(days=3)
        
        all_matches = today_matches + upcoming
        
        for match_data in all_matches:
            parsed = football_api.parse_match(match_data)
            match_id = parsed["id"]
            
            if not match_id:
                continue
            
            existing = db.query(Match).filter(Match.id == match_id).first()
            
            if existing:
                # Update existing
                existing.status = parsed["status"]
                existing.home_score = parsed["home_score"]
                existing.away_score = parsed["away_score"]
                existing.minute = parsed["minute"]
            else:
                # Create new
                from datetime import datetime
                utc_date = None
                if parsed["utc_date"]:
                    try:
                        utc_date = datetime.fromisoformat(
                            parsed["utc_date"].replace("Z", "+00:00")
                        )
                    except Exception:
                        pass
                
                match = Match(
                    id=match_id,
                    competition_id=parsed["competition_id"],
                    competition_name=parsed["competition_name"],
                    competition_emblem=parsed["competition_emblem"],
                    home_team_id=parsed["home_team_id"],
                    home_team_name=parsed["home_team_name"],
                    home_team_crest=parsed["home_team_crest"],
                    away_team_id=parsed["away_team_id"],
                    away_team_name=parsed["away_team_name"],
                    away_team_crest=parsed["away_team_crest"],
                    status=parsed["status"],
                    utc_date=utc_date,
                    home_score=parsed["home_score"],
                    away_score=parsed["away_score"],
                    stage=parsed["stage"],
                    group=parsed["group"]
                )
                db.add(match)
        
        db.commit()
        print(f"Synced {len(all_matches)} matches")
    
    except Exception as e:
        print(f"Sync error: {e}")
        db.rollback()
    finally:
        db.close()

async def sync_live_scores():
    """Update live match scores and send goal notifications"""
    db = SessionLocal()
    
    try:
        live_matches = await football_api.get_live_matches()
        
        for match_data in live_matches:
            parsed = football_api.parse_match(match_data)
            match_id = parsed["id"]
            
            if not match_id:
                continue
            
            existing = db.query(Match).filter(Match.id == match_id).first()
            
            if existing:
                old_home = existing.home_score or 0
                old_away = existing.away_score or 0
                new_home = parsed["home_score"] or 0
                new_away = parsed["away_score"] or 0
                
                # Detect goal - send notification
                if new_home > old_home:
                    await notify_goal(
                        db, match_id, existing.home_team_name,
                        existing, new_home, new_away
                    )
                elif new_away > old_away:
                    await notify_goal(
                        db, match_id, existing.away_team_name,
                        existing, new_home, new_away
                    )
                
                # Detect match start
                if existing.status in ["TIMED", "SCHEDULED"] and parsed["status"] == "IN_PLAY":
                    await notify_match_start(db, existing)
                
                # Detect halftime
                if existing.status == "IN_PLAY" and parsed["status"] == "PAUSED":
                    await notify_halftime(db, existing, new_home, new_away)
                
                # Detect fulltime
                if existing.status in ["IN_PLAY", "PAUSED"] and parsed["status"] == "FINISHED":
                    await notify_fulltime(db, existing, new_home, new_away)
                
                existing.status = parsed["status"]
                existing.home_score = parsed["home_score"]
                existing.away_score = parsed["away_score"]
                existing.minute = parsed["minute"]
        
        db.commit()
    
    except Exception as e:
        print(f"Live sync error: {e}")
        db.rollback()
    finally:
        db.close()

async def notify_goal(db, match_id, scoring_team, match, home_score, away_score):
    """Send goal notification"""
    tokens = get_match_fan_tokens(db, match)
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title=f"⚽ GOAL! {scoring_team}",
            body=f"{match.home_team_name} {home_score} - {away_score} {match.away_team_name}",
            data={"type": "goal", "match_id": str(match_id)}
        )

async def notify_match_start(db, match):
    tokens = get_match_fan_tokens(db, match)
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title="🔴 LIVE NOW",
            body=f"{match.home_team_name} vs {match.away_team_name} has kicked off!",
            data={"type": "match_start", "match_id": str(match.id)}
        )

async def notify_halftime(db, match, home_score, away_score):
    tokens = get_match_fan_tokens(db, match)
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title="⏸ Half Time",
            body=f"{match.home_team_name} {home_score} - {away_score} {match.away_team_name}",
            data={"type": "halftime", "match_id": str(match.id)}
        )

async def notify_fulltime(db, match, home_score, away_score):
    tokens = get_match_fan_tokens(db, match)
    if tokens:
        await firebase.send_multicast(
            tokens=tokens,
            title="🏁 Full Time",
            body=f"{match.home_team_name} {home_score} - {away_score} {match.away_team_name}",
            data={"type": "fulltime", "match_id": str(match.id)}
        )

def get_match_fan_tokens(db, match):
    """Get FCM tokens for fans of teams in this match"""
    home_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.home_team_id
    ).all()
    away_fans = db.query(User).join(FavouriteTeam).filter(
        FavouriteTeam.team_id == match.away_team_id
    ).all()
    all_fans = {u.id: u for u in home_fans + away_fans}.values()
    return [u.fcm_token for u in all_fans if u.fcm_token]
