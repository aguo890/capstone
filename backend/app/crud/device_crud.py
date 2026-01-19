# backend/app/crud/device_crud.py
from mysql.connector import MySQLConnection
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, UploadFile
import csv
import io

from ..models import schemas
from scripts.ansible_host_creation import create_ansible_inventory, generate_inventory_file
from scripts.ansible_control import scan_all_devices


def get_all_devices(db: MySQLConnection) -> List[Dict[str, Any]]:
    """Retrieves all devices."""
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM devices ORDER BY name")
    return cursor.fetchall()


def create_device(db: MySQLConnection, device: schemas.DeviceCreate) -> Dict[str, Any]:
    """Creates a new device."""
    cursor = db.cursor(dictionary=True)
    try:
        # Check for duplicate MAC
        cursor.execute("SELECT id FROM devices WHERE mac_address = %s", (device.mac_address,))
        if cursor.fetchone():
            return {"success": False, "message": "Device with this MAC address already exists."}

        cursor.execute(
            "INSERT INTO devices (name, mac_address, ip_address) VALUES (%s, %s, %s)",
            (device.name, device.mac_address, device.ip_address),
        )
        db.commit()
        # Sync ansible inventory after creating device
        sync_devices(db)
        return {"success": True, "message": "Device created successfully."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Error creating device: {str(e)}"}


def update_device(db: MySQLConnection, device_id: int, device_update: schemas.DeviceUpdate) -> Dict[str, Any]:
    """Updates an existing device."""
    cursor = db.cursor(dictionary=True)
    try:
        # Function to build dynamic update query
        fields = []
        values = []
        
        if device_update.name is not None:
            fields.append("name = %s")
            values.append(device_update.name)
        if device_update.mac_address is not None:
            fields.append("mac_address = %s")
            values.append(device_update.mac_address)
        if device_update.ip_address is not None:
            fields.append("ip_address = %s")
            values.append(device_update.ip_address)
            
        if not fields:
            return {"success": False, "message": "No fields to update."}
            
        values.append(device_id)
        query = f"UPDATE devices SET {', '.join(fields)} WHERE id = %s"
        
        cursor.execute(query, tuple(values))
        if cursor.rowcount == 0:
            return {"success": False, "message": "Device not found."}
            
        db.commit()
        # Sync ansible inventory after updating device
        sync_devices(db)
        return {"success": True, "message": "Device updated successfully."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Error updating device: {str(e)}"}


def delete_device(db: MySQLConnection, device_id: int) -> Dict[str, Any]:
    """Deletes a device."""
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("DELETE FROM devices WHERE id = %s", (device_id,))
        if cursor.rowcount == 0:
            return {"success": False, "message": "Device not found."}
        db.commit()
        # Sync ansible inventory after deleting device
        sync_devices(db)
        return {"success": True, "message": "Device deleted successfully."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Error deleting device: {str(e)}"}


async def bulk_create_devices_from_csv(db: MySQLConnection, file: UploadFile) -> Dict[str, Any]:
    """Parses a CSV file and creates devices in bulk."""
    try:
        contents = await file.read()
        decoded_content = contents.decode("utf-8")
        csv_reader = csv.reader(io.StringIO(decoded_content))
        
        # Expected format: Device IP, Device Mac Address, Device Name
        # Skip header if present? Let's assume user might not provide header or we detect it.
        # But user prompt said: "follows a specific format which looks like (Device IP, Device Mac Address, Device Name)"
        # We will try to parse row by row.
        
        created_count = 0
        errors = []
        
        cursor = db.cursor()

        for index, row in enumerate(csv_reader):
            if not row:
                continue
                
            # Quick heuristics to skip header if it looks like header
            if index == 0 and "ip" in row[0].lower() and "mac" in row[1].lower():
                continue

            if len(row) < 3:
                errors.append(f"Row {index+1}: Invalid format. Expected 3 columns.")
                continue

            ip_address = row[0].strip()
            mac_address = row[1].strip()
            name = row[2].strip()

            try:
                # Insert individually to handle errors gracefully or us executemany for speed. 
                # For robust feedback, individual is better here so we can report which failed.
                cursor.execute(
                    "INSERT INTO devices (name, mac_address, ip_address) VALUES (%s, %s, %s)",
                    (name, mac_address, ip_address),
                )
                created_count += 1
            except Exception as e:
                errors.append(f"Row {index+1} ({name}): {str(e)}")

        db.commit()

        # Create ansible inventory using bulk created devices
        ret_status = await create_ansible_inventory(file)

        # if ansible inventory creation failed, add error to errors list
        if ret_status['success'] == False:
            errors.append(ret_status['message'])
        
        if created_count == 0 and errors:
             return {"success": False, "message": "Failed to import any devices.", "errors": errors}
             
        message = f"Successfully imported {created_count} devices."
        if errors:
            message += f" ({len(errors)} errors occurred)"

        return {"success": True, "message": message, "errors": errors}

    except Exception as e:
        return {"success": False, "message": f"CSV Parse Error: {str(e)}"}


def delete_all_devices(db: MySQLConnection) -> Dict[str, Any]:
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("DELETE FROM devices")
        db.commit()
        # Sync ansible inventory after deleting all devices
        sync_devices(db)
        return {"success": True, "message": "All devices deleted successfully."}
    except Exception as e:
        db.rollback()
        return {"success": False, "message": f"Error deleting all devices: {str(e)}"}

def sync_devices(db: MySQLConnection) -> Dict[str, Any]:
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM devices")
        devices = cursor.fetchall()

        # create ansible inventory using bulk created devices
        ret_status = generate_inventory_file(devices)

        # if ansible inventory creation failed, add error to errors list
        if ret_status['success'] == False:
            print(ret_status['message'])
            # Scan all devices to create known_hosts file in container
            scan_all_devices()
            return {"success": False, "message": ret_status['message']}

        print("Devices synced successfully.")
        return {"success": True, "message": "Devices synced successfully."}
    except Exception as e:
        print(str(e))
        return {"success": False, "message": f"Error syncing devices: {str(e)}"}
    
