from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from services.cache import CacheService
import httpx
import json

router = APIRouter()
cache = CacheService()

@router.get("/")
async def get_highlights(
    limit: int = Query(default=20, le=50)
):
    """Get latest football highlights from YouTube"""
    cached = cache.get("highlights")
    if cached:
        return json.loads(cached)
    
    highlights = await fetch_youtube_highlights(limit)
    cache.set("highlights", json.dumps(highlights), ex=1800)  # 30 min cache
    return highlights

@router.get("/match/{match_id}")
async def get_match_highlights(match_id: int, db: Session = Depends(get_db)):
    """Get highlights for a specific match"""
    from models.models import Match
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    cache_key = f"highlights_{match_id}"
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)
    
    query = f"{match.home_team_name} vs {match.away_team_name} highlights"
    highlights = await search_youtube_highlights(query)
    cache.set(cache_key, json.dumps(highlights), ex=3600)
    return highlights

async def fetch_youtube_highlights(limit: int = 20):
    """Fetch latest football highlights from YouTube RSS"""
    channels = [
        "UCznj32AM2r98hZfTxHQNcGA",  # FIFA
        "UCBn-uKuPJJKDEZBBFT3XMFA",  # UEFA  
        "UC8JBiqu7nsFdWJf40bZaILQ",  # Premier League
        "UCWX3yGbODI3BLSqORqMtBlA",  # La Liga
    ]
    
    highlights = []
    
    async with httpx.AsyncClient(timeout=10) as client:
        for channel_id in channels:
            try:
                url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
                response = await client.get(url)
                if response.status_code == 200:
                    items = parse_youtube_feed(response.text)
                    highlights.extend(items)
            except Exception:
                continue
    
    # Sort by published date
    highlights.sort(key=lambda x: x.get("published", ""), reverse=True)
    return highlights[:limit]

async def search_youtube_highlights(query: str):
    """Search YouTube for specific match highlights"""
    # Use YouTube RSS search (no API key needed)
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            # Encode query
            import urllib.parse
            encoded = urllib.parse.quote(query)
            url = f"https://www.youtube.com/results?search_query={encoded}&sp=EgIIAQ%3D%3D"
            response = await client.get(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            
            # Extract video IDs from response
            import re
            video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', response.text)
            unique_ids = list(dict.fromkeys(video_ids))[:5]
            
            return [
                {
                    "video_id": vid,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "thumbnail": f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"
                }
                for vid in unique_ids
            ]
        except Exception:
            return []

def parse_youtube_feed(xml_text: str):
    """Parse YouTube RSS feed XML"""
    import xml.etree.ElementTree as ET
    
    results = []
    try:
        root = ET.fromstring(xml_text)
        ns = {
            'atom': 'http://www.w3.org/2005/Atom',
            'yt': 'http://www.youtube.com/xml/schemas/2015',
            'media': 'http://search.yahoo.com/mrss/'
        }
        
        for entry in root.findall('atom:entry', ns):
            video_id = entry.find('yt:videoId', ns)
            title = entry.find('atom:title', ns)
            published = entry.find('atom:published', ns)
            
            if video_id is not None and title is not None:
                vid = video_id.text
                results.append({
                    "video_id": vid,
                    "title": title.text,
                    "published": published.text if published is not None else "",
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "thumbnail": f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"
                })
    except Exception:
        pass
    
    return results
