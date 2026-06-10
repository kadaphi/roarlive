from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from routers import matches, streams, users, notifications, predictions, mining, highlights
from services.scheduler import start_scheduler, stop_scheduler
from database import engine, Base

# Create all tables
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    start_scheduler()
    yield
    # Shutdown
    stop_scheduler()

app = FastAPI(
    title="RoarLive API",
    description="Backend API for RoarLive football streaming app",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(matches.router, prefix="/api/matches", tags=["Matches"])
app.include_router(streams.router, prefix="/api/streams", tags=["Streams"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["Predictions"])
app.include_router(mining.router, prefix="/api/mining", tags=["Mining"])
app.include_router(highlights.router, prefix="/api/highlights", tags=["Highlights"])

@app.get("/")
def root():
    return {"status": "RoarLive API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
