# RoarLive Backend

Free football streaming app backend - FastAPI + PostgreSQL + Redis

## Setup

### 1. Clone to VPS
```bash
git clone https://github.com/kadaphi/roarlive.git /root/roarlive
```

### 2. Upload Firebase service account
```bash
scp firebase-service-account.json root@159.89.2.237:/root/roarlive/backend/firebase-service-account.json
```

### 3. Deploy
```bash
cd /root/roarlive/backend
chmod +x deploy.sh
./deploy.sh
```

### 4. Verify
```bash
systemctl status roarlive
curl http://159.89.2.237/health
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/matches/live | Live matches |
| GET | /api/matches/today | Today's fixtures |
| GET | /api/matches/upcoming | Upcoming matches |
| GET | /api/matches/{id} | Match detail |
| GET | /api/streams/{match_id} | Get streams for match |
| POST | /api/streams/{match_id}/report | Report broken stream |
| POST | /api/users/register | Register device |
| GET | /api/users/{device_id}/favourites | Get favourites |
| POST | /api/users/{device_id}/favourites | Add favourite |
| GET | /api/mining/config | Get mining config |
| GET | /api/predictions/leaderboard | Predictions leaderboard |
| POST | /api/predictions/submit | Submit prediction |
| GET | /api/highlights | Latest highlights |
| GET | /api/users/version/check | Check app version |

## Logs
```bash
journalctl -u roarlive -f
```
