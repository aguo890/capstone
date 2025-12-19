# backend\app\routers\dev_tools.py

from fastapi import APIRouter, HTTPException, Depends, Query
from ..core import database
from ..core.config import IS_DEV
from ..services.otp_service import get_stored_otp

router = APIRouter(prefix="/api/dev", tags=["Development Tools"])


@router.post("/seed")
def seed_dev_env(db=Depends(database.get_db)):
    """DEV ONLY: Wipes DB and creates prof/student accounts."""
    if not IS_DEV:
        raise HTTPException(status_code=403, detail="Not in Development Mode")
    database.seed_development_data(db)
    return {"message": "Development environment seeded."}


@router.get("/get-otp")
def get_otp_for_testing(email: str = Query(...)):
    """DEV ONLY: Exposes OTP for automated testing."""
    if not IS_DEV:
        raise HTTPException(status_code=404, detail="Endpoint not found.")
    otp_code = get_stored_otp(email)
    if not otp_code:
        raise HTTPException(status_code=404, detail=f"No active OTP found for {email}")
    return {"otp": otp_code}
