# backend\app\routers\dev_tools.py

from fastapi import APIRouter, HTTPException, Depends, Query
from ..core import database
from ..core.config import IS_DEV
from ..services.otp_service import get_stored_otp
from ..core.security import require_admin  # <--- ADD THIS IMPORT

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


# --- Lab Simulation & Actions ---


@router.post("/simulate/event", summary="Simulate a single device event")
def trigger_simulation(
    section_id: int = 1,
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """DEV ONLY: Simulates a single random student device event (connect/disconnect)."""
    return database.simulate_live_activity(conn=db, section_id=section_id)


@router.post("/simulate/bulk", summary="Simulate multiple device events")
def trigger_bulk_simulation(
    action: str = "login_surge",
    count: int = 5,
    section_id: int = 1,
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """DEV ONLY: Simulates multiple student device events at once."""
    return database.simulate_bulk_activity(
        conn=db, action_type=action, count=count, section_id=section_id
    )


@router.post("/actions/flush_room", summary="Forcefully clear all lab connections")
def force_flush_lab_room(
    db=Depends(database.get_db), admin_user: dict = Depends(require_admin)
):
    """DEV ONLY: Forcefully disconnects all devices from the lab room."""
    try:
        cleared_count = database.force_room_flush(conn=db)
        return {
            "status": "success",
            "message": f"Successfully flushed {cleared_count} connections.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
