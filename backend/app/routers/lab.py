# lab.py
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from fastapi.responses import StreamingResponse
from ..core import database
from ..core.security import require_admin, get_current_user, require_instructor
from ..models.schemas import LayoutTableUpdate, DeviceUplinkRequest
from ..models import schemas
from ..crud import device_crud
from ..core.database import get_db
from ..services import ansible_control
import asyncio
import json


router = APIRouter(tags=["Lab Real-time & Layout"])


@router.get("/devices")
def get_devices(section_id: Optional[int] = None, db=Depends(get_db)):
    devices_from_db = database.get_all_devices_with_status(db, section_id)
    
    # Existing read logic (enhanced with IP if available in DB query, but kept backward compat)
    # The database.get_all_devices_with_status needs a slight tweak to return IP too if we want it in the main view
    # But for now, let's just return what it returns + ensure we fit the frontend expectations.
    # Actually, for the Admin List, we want the raw list from device_crud probably?
    
    # Wait, the user wants "Device Management" tab.
    # If section_id is NONE, we are likely in Admin mode.
    # Let's check existing implementation of get_all_devices_with_status in database.py
    
    formatted_devices = []
    for device in devices_from_db:
        formatted_devices.append(
            {
                "id": device["id"],
                "name": device["name"],
                "mac_address": device["mac_address"],
                # Safely get ip_address if it exists in the row (it will after schema update)
                "ip_address": device.get("ip_address"), 
                "student_email": device["student_email"],
                "first_name": device["first_name"],
                "last_name": device["last_name"],
                "is_online": bool(device["is_online"]),
            }
        )
    return {"devices": formatted_devices}


@router.post("/devices")
def create_device(device: schemas.DeviceCreate, db=Depends(get_db), admin=Depends(require_admin)):
    result = device_crud.create_device(db, device)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.delete("/devices")
def delete_all_devices(db=Depends(get_db), admin=Depends(require_admin)):
    result = device_crud.delete_all_devices(db)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.put("/devices/{device_id}")
def update_device(device_id: int, device: schemas.DeviceUpdate, db=Depends(get_db), admin=Depends(require_admin)):
    result = device_crud.update_device(db, device_id, device)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.delete("/devices/{device_id}")
def delete_device(device_id: int, db=Depends(get_db), admin=Depends(require_admin)):
    result = device_crud.delete_device(db, device_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/devices/upload-csv")
async def upload_devices_csv(file: UploadFile = File(...), db=Depends(get_db), admin=Depends(require_admin)):
    result = await device_crud.bulk_create_devices_from_csv(db, file)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/restart_all")
def restart_all_devices(db=Depends(get_db), admin=Depends(require_instructor)):
    result = ansible_control.restart_all_devices()
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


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


@router.post("/devices/uplink")
async def device_uplink(payload: DeviceUplinkRequest, db=Depends(database.get_db)):
    # Extract data  
    data = payload.dict()

    print("Received device uplink:", data)

    if data['action'] == 'login':
        result = database.add_active_connection(conn=db, user_id=data['student_gwid'], device_id=data['mac_address'])
    elif data['action'] == 'logout':
        result = database.remove_active_connection(conn=db, user_id=data['student_gwid'], device_id=data['mac_address'])

    return result


@router.get("/activity/students")
def get_student_activity(db=Depends(get_db)):
    return database.get_online_students(db)

# Algorithm alerts receiver:

# Create a queue for alerts sent by the external algorithm script
alert_queue = asyncio.Queue()

@router.post("/alerts/push")
async def push_alert(request: Request):
    # Receives JSON alerts (in list of dicts form) from algorithm using requests.post()
    data = await request.json()
    if isinstance(data, list):
        for alert in data:
            await alert_queue.put(alert)
    else:
        await alert_queue.put(data)
    return {"status": "ok"}


@router.get("/alerts/stream")
async def stream_alerts():
    # Streams alerts to frontend via server-sent events (SSE).
    # Frontend example:
    #    const es = new EventSource("http://localhost:8000/alerts/stream");
    #    es.onmessage = (e) => console.log(JSON.parse(e.data));
    
    async def event_generator():
        while True:
            alert = await alert_queue.get()
            yield f"data: {json.dumps(alert)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
