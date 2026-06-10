import httpx
from bs4 import BeautifulSoup
import re
from typing import List, Dict
import asyncio

class StreamScraper:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.timeout = 10
    
    async def get_streams(self, home_team: str, away_team: str) -> List[Dict]:
        """Get streams from multiple sources with fallback"""
        tasks = [
            self.scrape_streameast(home_team, away_team),
            self.scrape_vipleague(home_team, away_team),
            self.scrape_sportsurge(home_team, away_team),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        streams = []
        for result in results:
            if isinstance(result, list):
                streams.extend(result)
        
        # Deduplicate by URL
        seen = set()
        unique = []
        for s in streams:
            if s["url"] not in seen:
                seen.add(s["url"])
                unique.append(s)
        
        return unique
    
    async def scrape_streameast(self, home_team: str, away_team: str) -> List[Dict]:
        """Scrape StreamEast for streams"""
        streams = []
        try:
            query = f"{home_team} {away_team}".lower().replace(" ", "-")
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get(
                    f"https://streameast.to/search/{query}"
                )
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "html.parser")
                    links = soup.find_all("a", href=re.compile(r"stream|live|watch"))
                    
                    for link in links[:3]:
                        href = link.get("href", "")
                        if href and "http" in href:
                            streams.append({
                                "source": "StreamEast",
                                "url": href,
                                "quality": "HD"
                            })
        except Exception as e:
            print(f"StreamEast scrape error: {e}")
        return streams
    
    async def scrape_vipleague(self, home_team: str, away_team: str) -> List[Dict]:
        """Scrape VIPLeague for streams"""
        streams = []
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get("https://vipleague.to/")
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "html.parser")
                    
                    # Find matches containing team names
                    home_lower = home_team.lower()
                    away_lower = away_team.lower()
                    
                    all_links = soup.find_all("a")
                    for link in all_links:
                        text = link.get_text().lower()
                        if (home_lower in text or away_lower in text):
                            href = link.get("href", "")
                            if href:
                                if not href.startswith("http"):
                                    href = f"https://vipleague.to{href}"
                                streams.append({
                                    "source": "VIPLeague",
                                    "url": href,
                                    "quality": "HD"
                                })
                                break
        except Exception as e:
            print(f"VIPLeague scrape error: {e}")
        return streams
    
    async def scrape_sportsurge(self, home_team: str, away_team: str) -> List[Dict]:
        """Scrape Sportsurge for streams"""
        streams = []
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True
            ) as client:
                response = await client.get("https://sportsurge.uno/")
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "html.parser")
                    
                    home_lower = home_team.lower()
                    away_lower = away_team.lower()
                    
                    all_links = soup.find_all("a")
                    for link in all_links:
                        text = link.get_text().lower()
                        if home_lower in text or away_lower in text:
                            href = link.get("href", "")
                            if href and "http" in href:
                                streams.append({
                                    "source": "Sportsurge",
                                    "url": href,
                                    "quality": "HD"
                                })
                                break
        except Exception as e:
            print(f"Sportsurge scrape error: {e}")
        return streams
    
    async def validate_stream(self, url: str) -> bool:
        """Check if a stream URL is accessible"""
        try:
            async with httpx.AsyncClient(timeout=5, headers=self.headers) as client:
                response = await client.head(url)
                return response.status_code < 400
        except Exception:
            return False
