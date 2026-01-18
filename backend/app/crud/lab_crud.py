import mysql.connector
from mysql.connector import Error
import random
from typing import List, Dict, Optional

# --- DEVICES & STATUS ---


def get_all_devices_with_status(conn, section_id=None):
    """
    Returns all 40 devices. If section_id is provided, checks active connections
    for that specific section to determine 'is_online' status.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT 
                    d.id,                         
                    d.name,                       
                    d.mac_address, 
                    u.gwid as student_gwid,
                    u.gwid as student_id,
                    u.email as student_email,
                    u.first_name,
                    u.last_name, 
                    COALESCE(ac.is_active, 0) as is_online
                FROM devices d
                LEFT JOIN active_connections ac 
                    ON d.mac_address = ac.device_id 
                    AND ac.is_active = 1
                    AND (%s IS NULL OR ac.section_id = %s)
                LEFT JOIN users u ON ac.user_id = u.gwid
                ORDER BY d.id ASC
            """
            cursor.execute(query, (section_id, section_id))
            return cursor.fetchall()
    except Error as e:
        print(f"Error fetching devices: {e}")
        return []


def get_online_students(conn):
    """
    Returns a list of students currently logged into the lab.
    Includes visual placeholders for the frontend monitoring view.
    """
    try:
        with conn.cursor(dictionary=True) as cursor:
            query = """
                SELECT 
                    u.gwid as id, 
                    CONCAT(u.first_name, ' ', u.last_name) as name,
                    CONCAT('LAB-0', (CAST(SUBSTR(u.gwid, 2) AS UNSIGNED) % 20) + 1) as computer_name,
                    'Low' as risk_level,
                    'https://canvas.gwu.edu/courses/123' as current_browsed_url,
                    'https://via.placeholder.com/400x250.png?text=Student+Screen' as last_screenshot_url,
                    ac.is_active as is_online
                FROM active_connections ac
                JOIN users u ON ac.user_id = u.gwid
                WHERE ac.is_active = 1
                GROUP BY u.gwid
            """
            cursor.execute(query)
            return cursor.fetchall()
    except Error as e:
        print(f"Error in get_online_students: {e}")
        return []


def force_room_flush(conn):
    """
    ADMIN/INSTRUCTOR ACTION: Kicks everyone off (deletes all active connections).
    """
    if not conn:
        raise Exception("Database connection failed")

    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM active_connections")
            cleared_count = cursor.rowcount
            conn.commit()
            return cleared_count
    except Error as e:
        conn.rollback()
        print(f"Force Flush Error: {e}")
        raise e


# --- LAYOUT MANAGEMENT ---


def get_lab_layout(conn):
    """
    Returns the stored floor plan configuration.
    """
    with conn.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, label, start_device_id as start, end_device_id as end, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols FROM layout_tables"
        )
        return cursor.fetchall()


def update_lab_layout(conn, layout_tables: List[Dict]):
    """
    Replaces the entire floor plan.
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute("TRUNCATE TABLE layout_tables")

            inserts = []
            for t in layout_tables:
                rows = t.get("grid_rows", 2)
                cols = t.get("grid_cols", 5)
                inserts.append(
                    (
                        t["label"],
                        t["start"],
                        t["end"],
                        t["ui_x"],
                        t["ui_y"],
                        t["width"],
                        t["height"],
                        t["rotation"],
                        rows,
                        cols,
                    )
                )

            if inserts:
                cursor.executemany(
                    """INSERT INTO layout_tables 
                       (label, start_device_id, end_device_id, ui_x, ui_y, width, height, rotation, grid_rows, grid_cols) 
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    inserts,
                )

            conn.commit()
            return {"success": True, "message": "Floor plan updated successfully"}
    except Error as e:
        conn.rollback()
        return {"success": False, "message": str(e)}


# --- SIMULATION LOGIC ---


def simulate_live_activity(conn, section_id=1):
    """
    Simulates random student login/logout events for testing.
    """
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    try:
        with conn.cursor(dictionary=True) as cursor:
            # 1. Identify Empty Devices
            cursor.execute(
                """
                SELECT mac_address, name FROM devices 
                WHERE mac_address NOT IN (SELECT device_id FROM active_connections WHERE is_active = 1)
            """
            )
            empty_devices = cursor.fetchall()

            # 2. Identify Offline Students in Section
            cursor.execute(
                """
                SELECT u.gwid as id, u.first_name 
                FROM users u
                JOIN enrollments e ON u.gwid = e.user_id
                WHERE u.role = 'student' AND e.section_id = %s
                AND u.gwid NOT IN (SELECT user_id FROM active_connections WHERE is_active = 1)
            """,
                (section_id,),
            )
            offline_students = cursor.fetchall()

            # 3. Identify Online Sessions (to kill)
            cursor.execute(
                """
                SELECT ac.id as connection_id, u.first_name, d.name as device_name
                FROM active_connections ac
                JOIN users u ON ac.user_id = u.gwid
                JOIN devices d ON ac.device_id = d.mac_address
                WHERE ac.is_active = 1
            """
            )
            active_sessions = cursor.fetchall()

            # 4. Decide Action
            action = "none"
            if not active_sessions and offline_students:
                action = "login"
            elif not offline_students and active_sessions:
                action = "logout"
            elif offline_students and active_sessions:
                action = random.choice(["login", "logout"])

            message = "No action possible."

            if action == "login" and empty_devices and offline_students:
                student = random.choice(offline_students)
                device = random.choice(empty_devices)
                cursor.execute(
                    """
                    INSERT INTO active_connections (user_id, section_id, device_id, is_active)
                    VALUES (%s, %s, %s, 1)
                """,
                    (student["id"], section_id, device["mac_address"]),
                )
                conn.commit()
                message = (
                    f"Student {student['first_name']} logged into {device['name']}"
                )

            elif action == "logout" and active_sessions:
                session = random.choice(active_sessions)
                cursor.execute(
                    "DELETE FROM active_connections WHERE id = %s",
                    (session["connection_id"],),
                )
                conn.commit()
                message = f"Student {session['first_name']} logged off {session['device_name']}"

            return {"status": "success", "action": action, "message": message}

    except Error as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}


def simulate_bulk_activity(conn, action_type="login_surge", count=5, section_id=2):
    """
    Handles bulk simulation events: Login Surge, Logout Surge, Clear All.
    """
    if not conn:
        return {"status": "error", "message": "No DB Connection"}

    message = ""
    changes_made = 0

    try:
        with conn.cursor(dictionary=True) as cursor:
            if action_type == "clear_all":
                cursor.execute(
                    "DELETE FROM active_connections WHERE section_id = %s",
                    (section_id,),
                )
                changes_made = cursor.rowcount
                conn.commit()
                message = f"Class dismissed for Section {section_id}. {changes_made} students logged out."

            elif action_type == "login_surge":
                # Clear others to make room
                cursor.execute(
                    "DELETE FROM active_connections WHERE section_id != %s",
                    (section_id,),
                )
                conn.commit()

                # Get empty devices
                cursor.execute(
                    """
                    SELECT mac_address FROM devices 
                    WHERE mac_address NOT IN (SELECT device_id FROM active_connections WHERE is_active = 1)
                    ORDER BY RAND() LIMIT %s
                """,
                    (count,),
                )
                empty_devs = [row["mac_address"] for row in cursor.fetchall()]

                # Get offline students
                cursor.execute(
                    """
                    SELECT u.gwid FROM users u
                    JOIN enrollments e ON u.gwid = e.user_id
                    WHERE u.role='student' AND e.section_id = %s
                    AND u.gwid NOT IN (SELECT user_id FROM active_connections WHERE is_active = 1)
                    ORDER BY RAND() LIMIT %s
                """,
                    (section_id, len(empty_devs)),
                )
                offline_users = [row["gwid"] for row in cursor.fetchall()]

                pairs = []
                for i in range(min(len(empty_devs), len(offline_users))):
                    pairs.append((offline_users[i], section_id, empty_devs[i]))

                if pairs:
                    cursor.executemany(
                        """
                        INSERT INTO active_connections (user_id, section_id, device_id, is_active)
                        VALUES (%s, %s, %s, 1)
                    """,
                        pairs,
                    )
                    conn.commit()
                    changes_made = cursor.rowcount
                    message = f"Rush hour! {changes_made} students logged into Section {section_id}."
                else:
                    message = "Lab is fully occupied or no students available."

            elif action_type == "logout_surge":
                cursor.execute(
                    "SELECT id FROM active_connections WHERE section_id = %s ORDER BY RAND() LIMIT %s",
                    (section_id, count),
                )
                victims = cursor.fetchall()
                if victims:
                    ids = [v["id"] for v in victims]
                    fmt = ", ".join(["%s"] * len(ids))
                    cursor.execute(
                        f"DELETE FROM active_connections WHERE id IN ({fmt})",
                        tuple(ids),
                    )
                    conn.commit()
                    changes_made = cursor.rowcount
                    message = f"{changes_made} students left Section {section_id}."

        return {"status": "success", "message": message, "changes": changes_made}
    except Error as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
