"""Health check endpoint"""
from fastapi import APIRouter
from datetime import datetime

router = APIRouter()

@router.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "SOCBox",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
    }
