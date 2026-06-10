import httpx
from config import settings
from typing import Optional

class FootballAPIService:
    def __init__(self):
        self.base_url = settings.FOOTBALL_API_URL
        self.headers = {
            "X-Auth-Token": settings.FOOTBALL_API_KEY
        }
        # Competition IDs we want to cover
        self.competitions = [
            2001,  # Champions League
            2021,  # Premier League
            2014,  # La Liga
            2002,  # Bundesliga
            2019,  # Serie A
            2015,  # Ligue 1
            2003,  # Eredivisie
            2017,  # Primeira Liga
            2016,  # Championship
            2013,  # Brasileirao
            2000,  # World Cup
            2018,  # European Championship
        ]
    
    async def get_today_matches(self):
        """Fetch today's matches from all competitions"""
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/matches",
                    headers=self.headers,
                    params={
                        "dateFrom": today,
                        "dateTo": today
                    }
                )
                if response.status_code == 200:
                    return response.json().get("matches", [])
            except Exception as e:
                print(f"Football API error: {e}")
        return []
    
    async def get_live_matches(self):
        """Fetch currently live matches"""
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/matches",
                    headers=self.headers,
                    params={"status": "LIVE"}
                )
                if response.status_code == 200:
                    return response.json().get("matches", [])
            except Exception as e:
                print(f"Football API error: {e}")
        return []
    
    async def get_match(self, match_id: int):
        """Get single match details"""
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/matches/{match_id}",
                    headers=self.headers
                )
                if response.status_code == 200:
                    return response.json()
            except Exception as e:
                print(f"Football API error: {e}")
        return None
    
    async def get_upcoming_matches(self, days: int = 7):
        """Fetch upcoming matches"""
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        date_from = now.strftime("%Y-%m-%d")
        date_to = (now + timedelta(days=days)).strftime("%Y-%m-%d")
        
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/matches",
                    headers=self.headers,
                    params={
                        "dateFrom": date_from,
                        "dateTo": date_to,
                        "status": "SCHEDULED,TIMED"
                    }
                )
                if response.status_code == 200:
                    return response.json().get("matches", [])
            except Exception as e:
                print(f"Football API error: {e}")
        return []
    
    def parse_match(self, match_data: dict) -> dict:
        """Parse API match data into our format"""
        return {
            "id": match_data.get("id"),
            "competition_id": match_data.get("competition", {}).get("id"),
            "competition_name": match_data.get("competition", {}).get("name"),
            "competition_emblem": match_data.get("competition", {}).get("emblem"),
            "home_team_id": match_data.get("homeTeam", {}).get("id"),
            "home_team_name": match_data.get("homeTeam", {}).get("name", ""),
            "home_team_crest": match_data.get("homeTeam", {}).get("crest"),
            "away_team_id": match_data.get("awayTeam", {}).get("id"),
            "away_team_name": match_data.get("awayTeam", {}).get("name", ""),
            "away_team_crest": match_data.get("awayTeam", {}).get("crest"),
            "status": match_data.get("status", "SCHEDULED"),
            "utc_date": match_data.get("utcDate"),
            "home_score": match_data.get("score", {}).get("fullTime", {}).get("home"),
            "away_score": match_data.get("score", {}).get("fullTime", {}).get("away"),
            "minute": match_data.get("minute"),
            "stage": match_data.get("stage"),
            "group": match_data.get("group")
        }
