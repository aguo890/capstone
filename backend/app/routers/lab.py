from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
import mysql.connector
from ..core import database
from ..core.security import require_admin
from ..models.schemas import LayoutTableUpdate, DeviceUplinkRequest

router = APIRouter()


@router.get("/get_devices")
def get_devices(section_id: Optional[int] = None, db=Depends(database.get_db)):
    """
    Fetches devices/students.
    Maps database columns directly to the new frontend Interface.
    """
    devices_from_db = database.get_all_devices_with_status(db, section_id)

    formatted_devices = []
    for device in devices_from_db:
        # Note: The database function returns keys:
        # id, name, mac_address, is_online, student_email, first_name, last_name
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


@router.get("/api/layout")
def get_room_layout(db=Depends(database.get_db)):
    """Returns the configured visual layout of the lab."""
    return {"layout": database.get_lab_layout(db)}


@router.post("/api/layout/update")
def update_room_layout(
    payload: List[LayoutTableUpdate],
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """Manager Mode: Overwrites the physical room configuration."""
    # Convert Pydantic models to dictionaries, preserving aliases (handled by Pydantic internals)
    data = [item.dict(by_alias=True) for item in payload]
    result = database.update_lab_layout(db, data)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])
    return result


@router.post("/api/simulate/event")
def trigger_simulation(
    section_id: int = 1,
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """Chaos Button: Randomly logs a student in or out."""
    result = database.simulate_live_activity(conn=db, section_id=section_id)
    return result


@router.post("/api/simulate/bulk")
def trigger_bulk_simulation(
    action: str = "random",
    count: int = 5,
    section_id: int = 1,
    db=Depends(database.get_db),
    admin_user: dict = Depends(require_admin),
):
    """Triggers mass events (login_surge, logout_surge, clear_all)."""
    result = database.simulate_bulk_activity(
        conn=db, action_type=action, count=count, section_id=section_id
    )
    return result


@router.post("/device_uplink")
async def device_uplink(payload: DeviceUplinkRequest):
    data = payload.dict()
    print("Received device uplink:", data)
    return {"status": "success", "message": "Device uplink received", "data": data}


@router.get("/api/activity/students")
def get_student_activity(db=Depends(database.get_db)):
    """Provides the data for the live student activity dashboard."""
    return database.get_online_students(db)


@router.post("/api/admin/actions/flush_room")
def force_flush_lab_room(
    db=Depends(database.get_db), admin_user: dict = Depends(require_admin)
):
    """
    ADMIN ACTION: Immediately clears all entries from the active_connections table.
    """
    try:
        cleared_count = database.force_room_flush(conn=db)
        return {
            "status": "success",
            "message": f"Successfully flushed the lab. {cleared_count} active connections cleared.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
