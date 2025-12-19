from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from ..core import database
from ..core.security import require_admin, get_current_user, require_instructor
from ..models.schemas import LayoutTableUpdate, DeviceUplinkRequest
from ..core.database import get_db

router = APIRouter(tags=["Lab Real-time & Layout"])


@router.get("/devices")
def get_devices(section_id: Optional[int] = None, db=Depends(get_db)):
    devices_from_db = database.get_all_devices_with_status(db, section_id)

    formatted_devices = []
    for device in devices_from_db:
        formatted_devices.append(
            {
                "id": device["id"],
                "name": device["name"],
                "mac_address": device["mac_address"],
                "student_email": device["student_email"],
                "first_name": device["first_name"],
                "last_name": device["last_name"],
                "is_online": bool(device["is_online"]),
            }
        )
    return {"devices": formatted_devices}


@router.get("/layout")
def get_room_layout(db=Depends(get_db)):
    """Returns the configured visual layout of the lab."""
    return {"layout": database.get_lab_layout(db)}


@router.post("/layout/update")
def update_room_layout(
    payload: List[LayoutTableUpdate],
    db=Depends(get_db),
    user: dict = Depends(require_instructor),  # Allow instructors to save
):
    """
    Overwrites the physical room configuration.
    """
    # Convert Pydantic models to dicts
    data = [item.model_dump() for item in payload]
    result = database.update_lab_layout(db, data)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])
    return result


@router.post("/simulate/event")
def trigger_simulation(
    section_id: int = 1,
    db=Depends(get_db),
    admin_user: dict = Depends(require_admin),
):
    return database.simulate_live_activity(conn=db, section_id=section_id)


@router.post("/simulate/bulk")
def trigger_bulk_simulation(
    action: str = "random",
    count: int = 5,
    section_id: int = 1,
    db=Depends(get_db),
    admin_user: dict = Depends(require_admin),
):
    return database.simulate_bulk_activity(
        conn=db, action_type=action, count=count, section_id=section_id
    )


@router.post("/uplink")
async def device_uplink(payload: DeviceUplinkRequest):
    data = payload.dict()
    print("Received device uplink:", data)
    return {"status": "success", "message": "Device uplink received", "data": data}


@router.get("/activity/students")
def get_student_activity(db=Depends(get_db)):
    return database.get_online_students(db)


@router.post("/admin/actions/flush_room")
def force_flush_lab_room(db=Depends(get_db), admin_user: dict = Depends(require_admin)):
    try:
        cleared_count = database.force_room_flush(conn=db)
        return {
            "status": "success",
            "message": f"Successfully flushed {cleared_count} connections.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
