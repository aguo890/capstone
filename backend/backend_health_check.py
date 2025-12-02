import requests
import json
import sys
import time

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000"
INSTRUCTOR_LOGIN = {"email": "prof@gwu.edu", "password": "hardtoguesspassword"}
ADMIN_LOGIN = {"email": "aguo890@gwmail.gwu.edu", "password": "hardtoguesspassword"}
TA_LOGIN = {"email": "ta@gwu.edu", "password": "hardtoguesspassword"}
TEST_GWID_FORMAT = "G"  # We expect GWIDs to start with 'G'


# ANSI Colors for Debug Output
class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"


def log_section(title):
    print(f"\n{Colors.HEADER}=== {title} ==={Colors.ENDC}")


def log_pass(msg):
    print(f"{Colors.OKGREEN}✓ PASS:{Colors.ENDC} {msg}")


def log_fail(msg, detail=None):
    print(f"{Colors.FAIL}✗ FAIL:{Colors.ENDC} {msg}")
    if detail:
        print(f"  {Colors.WARNING}» DEBUG:{Colors.ENDC} {detail}")


def validate_string_id(value, field_name):
    if not isinstance(value, str):
        return False, f"Expected String for {field_name}, got {type(value)}"
    if not value.startswith(TEST_GWID_FORMAT):
        return (
            False,
            f"{field_name} '{value}' does not look like a GWID (Should start with '{TEST_GWID_FORMAT}')",
        )
    return True, ""


# --- TESTS ---


def test_1_health_check():
    """Verifies server is reachable."""
    log_section("TEST 1: Server Connectivity")
    try:
        r = requests.get(f"{API_URL}/")
        if r.status_code == 200:
            log_pass("Root endpoint reachable.")
            return True
        else:
            log_fail(f"Status {r.status_code}", r.text)
            return False
    except Exception as e:
        log_fail("Connection refused.", str(e))
        return False


def test_2_login_types():
    """Verifies that User Login returns the CORRECT Phase 10 Schema."""
    log_section("TEST 2: Authentication Schema")
    try:
        r = requests.post(f"{API_URL}/api/login", json=INSTRUCTOR_LOGIN)

        if r.status_code != 200:
            log_fail(f"Login Failed ({r.status_code})", r.text)
            return False

        data = r.json()

        # SCHEMA CHECK
        # We expect: { "id": "G99999991", "email": "...", "user_type": "instructor", ... }

        # 1. Check ID Type (MUST BE STRING NOW)
        if isinstance(data["id"], str):
            log_pass(f"User ID is String ({data['id']}) - Phase 10 Compliant.")
        else:
            log_fail(
                f"User ID is {type(data['id'])}.",
                "Frontend will crash. Update schemas.py or database.py.",
            )
            return False

        # 2. Check Role
        if data["user_type"] in ["instructor", "student", "admin"]:
            log_pass(f"User Type Valid: {data['user_type']}")
        else:
            log_fail("User Type Invalid", data["user_type"])

        return data["id"]  # Return GWID for next test

    except Exception as e:
        log_fail("Login Request Exception", str(e))
        return False


def test_3_section_roster(instructor_gwid):
    """Verifies strict typing for Section IDs and Instructor IDs."""
    log_section(f"TEST 3: Section Lists (Instructor: {instructor_gwid})")

    # 1. Test Endpoint
    try:
        url = f"{API_URL}/api/sections/{instructor_gwid}"
        print(f"  Fetching: {url}")
        r = requests.get(url)

        if r.status_code == 422:
            log_fail(
                "Validation Error (422)",
                "Likely sending String GWID but backend expects Integer ID in main.py",
            )
            return None
        if r.status_code != 200:
            log_fail(f"HTTP Error {r.status_code}", r.text)
            return None

        data = r.json()
        sections = data.get("sections", [])

        if not sections:
            print("  (No sections found to validate)")
            return None

        # 2. Validate Row Structure
        first_section = sections[0]
        valid_section_id = first_section.get("section_id")

        # Check if Instructor ID in the section object is a string match
        if str(first_section["instructor_id"]) == instructor_gwid:
            log_pass("Section link matches Instructor GWID.")
        else:
            log_fail(
                f"Mismatch: Section has {first_section['instructor_id']}, expected {instructor_gwid}"
            )

        return valid_section_id

    except Exception as e:
        log_fail("Section Request Exception", str(e))
        return None


def test_4_device_map():
    """Deep check of the Main Dashboard Data (Critical Path)."""
    log_section("TEST 4: Lab Overview & Devices")

    try:
        # Request Section 1 Devices
        r = requests.get(f"{API_URL}/get_devices?section_id=1")

        if r.status_code != 200:
            log_fail(f"Endpoint Error {r.status_code}", r.text)
            return False

        data = r.json()
        devices = data.get("devices", [])

        if len(devices) == 0:
            log_fail("Device List Empty", "Did you run the Seeder? (check database.py)")
            return False

        # Verify exact capacity (should be 40 per Seeder)
        if len(devices) == 40:
            log_pass(f"Retrieved correct lab capacity: {len(devices)} Devices.")
        else:
            print(
                f"  {Colors.WARNING}» WARNING:{Colors.ENDC} Lab capacity is {len(devices)}, expected 40."
            )

        # DEEP INSPECTION OF ROW 0
        d0 = devices[0]

        # 1. Device ID (Should represent Physical ID 1-40) -> INT
        if isinstance(d0["id"], int):
            log_pass("Device.id is Integer (Correct for Map logic).")
        else:
            log_fail("Device.id type error", f"Expected int, got {type(d0['id'])}")

        # 2. Mac Address
        if "mac_address" in d0:
            log_pass("Device has mac_address.")
        else:
            log_fail("Missing mac_address field")

        # 3. Student Linkage (Check Types when Student is present)
        # We search for ANY online device in the list to validate the user schema
        online_dev = next((d for d in devices if d["is_online"]), None)

        if online_dev:
            print(f"  > Validating Online User in Slot {online_dev['id']}...")

            # Check student_gwid
            ok, msg = validate_string_id(online_dev.get("student_gwid"), "student_gwid")
            if ok:
                log_pass("Online User has valid String GWID.")
            else:
                log_fail("Online User ID invalid", msg)
                return False

            # Check if student_email is string
            if isinstance(online_dev.get("student_email"), str):
                log_pass("Online User has Email.")
            else:
                log_fail("Online User missing Email.")
        else:
            print(
                "  (Skipping Student Schema check - No students currently logged in. Run Simulation to test this.)"
            )

        return True

    except Exception as e:
        log_fail("Device Map Exception", str(e))
        return False


def test_5_roster_consistency(section_id):
    """
    NEW TEST: Compares Section Metadata (student_count) vs Actual Roster List.
    This ensures DB Joins and Foreign Keys are consistent.
    """
    log_section(f"TEST 5: Roster Enrollment Consistency (Section {section_id})")

    if not section_id:
        print("  (Skipping: No section ID provided)")
        return False

    try:
        # 1. Get Expected Count from Summary Endpoint
        r_sum = requests.get(f"{API_URL}/api/sections/G99999991")  # Prof ID
        data_sum = r_sum.json()
        target_section = next(
            (s for s in data_sum.get("sections", []) if s["section_id"] == section_id),
            None,
        )

        if not target_section:
            log_fail("Section missing from Instructor summary.")
            return False

        expected_count = target_section.get("student_count", 0)
        print(f"  > Expecting {expected_count} students per summary.")

        # 2. Get Actual List from Roster Endpoint
        r_list = requests.get(f"{API_URL}/api/sections/{section_id}/roster")
        actual_roster = r_list.json()
        actual_count = len(actual_roster)
        print(f"  > Retrieved {actual_count} students from roster list.")

        # 3. Compare
        if expected_count == actual_count:
            log_pass("Counts match. Database Reference Integrity is Intact.")
        else:
            log_fail(
                f"Count Mismatch! Metadata says {expected_count}, but List has {actual_count}."
            )

        # 4. Deep Check Roster Types (GWID Verification)
        if actual_roster:
            sample_student = actual_roster[0]
            ok, msg = validate_string_id(
                sample_student.get("id"), "Roster student 'id'"
            )  # Front end alias
            if ok:
                log_pass("Roster uses String ID for Frontend compatibility.")
            else:
                log_fail("Roster ID Invalid", msg)

        return True

    except Exception as e:
        log_fail("Roster Consistency Exception", str(e))
        return False


def test_6_system_health():
    """Verifies Simulation and Layout Engines are responding."""
    log_section("TEST 6: System & Simulation Health")

    # A. Check Layout Config
    try:
        r_layout = requests.get(f"{API_URL}/api/layout")
        layout = r_layout.json().get("layout", [])
        if isinstance(layout, list):
            log_pass(f"Layout engine responding (Tables: {len(layout)}).")
        else:
            log_fail("Layout response is not a list.")
    except:
        log_fail("Layout Engine down.")

    # B. Simulation (Write Access)
    try:
        r_sim = requests.post(f"{API_URL}/api/simulate/event?section_id=1")
        if r_sim.status_code == 200:
            log_pass(f"Simulation Event Triggered: {r_sim.json().get('message', 'OK')}")
        else:
            log_fail(f"Simulation Failed ({r_sim.status_code})")
    except:
        log_fail("Simulation Endpoint Unreachable.")


def test_7_file_io():
    """Verifies Dual-Path File System (Instructor Shared vs Student Submission)."""
    log_section("TEST 7: File I/O & Dual-Path Storage")

    # A. INSTRUCTOR UPLOAD (General Storage)
    inst_filename = f"health_check_prof_{int(time.time())}.txt"
    files = {"files": (inst_filename, "Class Syllabus Content", "text/plain")}

    try:
        print(f"  > Uploading Instructor File: {inst_filename}")
        r_inst = requests.post(f"{API_URL}/api/upload", files=files)

        if r_inst.status_code == 201:
            log_pass("Instructor Upload Success (stored in ./instructor_files).")
        else:
            log_fail(f"Instructor Upload Failed ({r_inst.status_code})", r_inst.text)
            return False

        # Verify Listing
        r_list = requests.get(f"{API_URL}/api/files")
        file_list = r_list.json()
        found = any(f["original_filename"] == inst_filename for f in file_list)
        if found:
            log_pass("File verified in Instructor Index.")
        else:
            log_fail("File missing from Instructor Index.")

    except Exception as e:
        log_fail("Instructor I/O Exception", str(e))

    # B. STUDENT UPLOAD (User ID Linkage)
    stud_filename = f"health_check_homework_{int(time.time())}.txt"
    files_stud = {"files": (stud_filename, "Homework Content", "text/plain")}
    # Use Alice (seeded student) for authentication linkage
    data_stud = {"email": "alice.anderson@gwu.edu"}

    try:
        print(f"  > Uploading Student File: {stud_filename}")
        r_stud = requests.post(
            f"{API_URL}/api/upload/student", files=files_stud, data=data_stud
        )

        if r_stud.status_code == 200:
            log_pass("Student Upload Success (Linked to Alice's GWID).")
        else:
            log_fail(f"Student Upload Failed ({r_stud.status_code})", r_stud.text)
            return False

        # Verify Student View
        r_view = requests.get(f"{API_URL}/api/files/student")
        submissions = r_view.json()

        # Look for the file linked to Alice
        found_sub = any(
            s["original_filename"] == stud_filename and s["first_name"] == "Alice"
            for s in submissions
        )
        if found_sub:
            log_pass(
                "File verified in Student Submissions View (with joined User Data)."
            )
        else:
            log_fail("Submission missing or not linked to Student Identity.")

    except Exception as e:
        log_fail("Student I/O Exception", str(e))

    return True


def test_8_download_access():
    """
    Verifies Law #3: The 'Unified Download Endpoint' must serve bytes
    regardless of whether the file is in /instructor_files or /student_submissions.
    """
    log_section("TEST 8: Unified Download Integrity")

    # 1. Get a target filename (Using the Instructor file we just uploaded in Test 7)
    try:
        r_list = requests.get(f"{API_URL}/api/files")
        files = r_list.json()
        if not files:
            log_fail("No files found to test download.", "Run Test 7 first.")
            return False

        target_file = files[0]["stored_filename"]  # The UUID filename on disk
        original_name = files[0]["original_filename"]
    except Exception as e:
        log_fail("Could not retrieve file list for download test.", str(e))
        return False

    # 2. Attempt Download
    download_url = f"{API_URL}/api/download/{target_file}"
    print(f"  Fetching: {download_url}")

    try:
        r_down = requests.get(download_url)
        if r_down.status_code == 200:
            # Check if we got bytes
            content_size = len(r_down.content)
            if content_size > 0:
                log_pass(
                    f"Download successful! ({content_size} bytes received for {original_name})"
                )
            else:
                log_fail("Download returned 200 OK but body was empty.")
        else:
            log_fail(f"Download Endpoint Failed ({r_down.status_code})", r_down.text)
            return False

    except Exception as e:
        log_fail("Download Request Exception", str(e))
        return False

    return True


def test_9_classroom_mechanics():
    """
    Verifies Law #2: Simulation Engine capabilities for Bulk Login (Surge)
    and Room Flushing (Dismiss Class).
    """
    log_section("TEST 9: Classroom Mechanics (Surge & Flush)")

    section_id = 2

    # A. Login Surge (Fill the Room)
    print("  > Triggering 'Login Surge' (Adding 5 students)...")
    try:
        r_surge = requests.post(
            f"{API_URL}/api/simulate/bulk?action=login_surge&count=5&section_id={section_id}"
        )
        if r_surge.status_code == 200:
            msg = r_surge.json().get("message", "")
            print(f"    Server: {msg}")
        else:
            log_fail("Surge Request Failed", r_surge.text)
            return False

        # Verify Count > 0
        r_check = requests.get(f"{API_URL}/get_devices?section_id={section_id}")
        devices = r_check.json().get("devices", [])
        online_count = sum(1 for d in devices if d["is_online"])

        if online_count >= 5:
            log_pass(f"Surge verified. Online Count: {online_count}")
        else:
            log_fail(f"Surge failed. Expected >=5, got {online_count}")
            return False

    except Exception as e:
        log_fail("Simulation Surge Exception", str(e))
        return False

    # B. Clear Room (Class Dismissed)
    print("  > Triggering 'Clear All' (Dismiss Class)...")
    try:
        time.sleep(1)  # Short grace period
        r_clear = requests.post(
            f"{API_URL}/api/simulate/bulk?action=clear_all&section_id={section_id}"
        )

        if r_clear.status_code == 200:
            # Verify Count == 0
            r_check2 = requests.get(f"{API_URL}/get_devices?section_id={section_id}")
            devices2 = r_check2.json().get("devices", [])
            online_count_2 = sum(1 for d in devices2 if d["is_online"])

            if online_count_2 == 0:
                log_pass("Room Flush Verified (0 Students online). Law #2 Compliant.")
            else:
                log_fail(f"Room Flush Failed. Still {online_count_2} students online.")
                return False
        else:
            log_fail("Clear Request Failed", r_clear.text)
            return False

    except Exception as e:
        log_fail("Simulation Clear Exception", str(e))
        return False

    return True


def test_10_admin_analytics():
    """Verifies Admin role authentication and protected API access."""
    log_section("TEST 10: Admin Analytics & Stats")
    s = requests.Session()  # Use a session to persist the admin login cookie

    # 1. Authenticate as Admin
    try:
        r_login = s.post(f"{API_URL}/api/login", json=ADMIN_LOGIN)
        if r_login.status_code != 200:
            log_fail(f"Admin Login Failed ({r_login.status_code})", r_login.text)
            return False

        login_data = r_login.json()
        if login_data.get("user_type") != "admin":
            log_fail(
                "Logged in, but role is not 'admin'.",
                f"Role received: {login_data.get('user_type')}",
            )
            return False
        log_pass("Admin login successful, role confirmed.")

    except Exception as e:
        log_fail("Admin Login Request Exception", str(e))
        return False

    # 2. Access Protected Admin Endpoint & Verify Schema
    try:
        r_stats = s.get(f"{API_URL}/api/admin/stats")
        if r_stats.status_code != 200:
            log_fail(
                f"Admin stats endpoint failed ({r_stats.status_code})", r_stats.text
            )
            return False

        stats = r_stats.json()
        required_keys = ["count_students", "count_instructors", "storage_bytes"]
        missing_keys = [key for key in required_keys if key not in stats]

        if missing_keys:
            log_fail(
                "Stats response missing required keys.",
                f"Missing: {', '.join(missing_keys)}",
            )
            return False

        log_pass("Admin stats payload contains all required keys.")
        print(
            f"  > Students: {stats['count_students']}, Instructors: {stats['count_instructors']}, Storage: {stats['storage_bytes']} bytes"
        )
        return True

    except Exception as e:
        log_fail("Admin Stats Request Exception", str(e))
        return False


def test_11_admin_file_purge():
    """
    Verifies the destructive 'Purge All Files' admin action.
    Uploads files, calls the purge endpoint, and verifies both indexes are empty.
    """
    log_section("TEST 11: Admin File Purge Action")
    s = requests.Session()

    # 1. Authenticate as Admin
    try:
        r_login = s.post(f"{API_URL}/api/login", json=ADMIN_LOGIN)
        if r_login.status_code != 200 or r_login.json().get("user_type") != "admin":
            log_fail("Admin login failed for setup.", r_login.text)
            return False
        log_pass("Admin session started for test setup.")
    except Exception as e:
        log_fail("Admin login exception during setup.", str(e))
        return False

    # 2. Setup: Upload one of each file type to ensure data exists
    # Instructor file
    inst_filename = f"purge_test_inst_{int(time.time())}.txt"
    files_inst = {
        "files": (inst_filename, "Instructor file to be purged", "text/plain")
    }
    try:
        r_inst = s.post(f"{API_URL}/api/upload", files=files_inst)
        if r_inst.status_code != 201:
            log_fail("Setup failed: Could not upload instructor file.")
            return False
    except Exception as e:
        log_fail("Setup exception (instructor upload)", str(e))
        return False

    # Student file
    stud_filename = f"purge_test_stud_{int(time.time())}.txt"
    files_stud = {"files": (stud_filename, "Student file to be purged", "text/plain")}
    data_stud = {"email": "alice.anderson@gwu.edu"}
    try:
        r_stud = s.post(
            f"{API_URL}/api/upload/student", files=files_stud, data=data_stud
        )
        if r_stud.status_code != 200:
            log_fail("Setup failed: Could not upload student file.")
            return False
    except Exception as e:
        log_fail("Setup exception (student upload)", str(e))
        return False

    log_pass("Setup complete: Test files uploaded.")

    # 3. Action: Call the purge endpoint
    try:
        r_purge = s.post(f"{API_URL}/api/admin/actions/purge_all_files")
        if r_purge.status_code != 200:
            log_fail(
                f"Purge endpoint failed with status {r_purge.status_code}", r_purge.text
            )
            return False

        purge_data = r_purge.json()
        # Check the new, detailed response structure
        if (
            purge_data.get("db_records_deleted", {}).get("instructor", 0) > 0
            and purge_data.get("db_records_deleted", {}).get("student", 0) > 0
        ):
            log_pass(f"Purge API call successful. Response: {purge_data}")
        else:
            log_fail(
                "Purge API responded OK, but reported 0 DB records deleted.", purge_data
            )
            return False

    except Exception as e:
        log_fail("Purge request exception.", str(e))
        return False

    # 4. Verification: Check if file lists are now empty
    try:
        # Check instructor files
        r_list_inst = s.get(f"{API_URL}/api/files")
        if len(r_list_inst.json()) == 0:
            log_pass("Instructor file index is empty after purge.")
        else:
            log_fail(
                "Instructor file index is NOT empty after purge.",
                f"Found {len(r_list_inst.json())} files.",
            )
            return False

        # Check student files
        r_list_stud = s.get(f"{API_URL}/api/files/student")
        if len(r_list_stud.json()) == 0:
            log_pass("Student submission index is empty after purge.")
        else:
            log_fail(
                "Student submission index is NOT empty after purge.",
                f"Found {len(r_list_stud.json())} submissions.",
            )
            return False

    except Exception as e:
        log_fail("Verification GET request exception.", str(e))
        return False

    return True


def test_12_ta_access_control():
    """
    Verifies Law #6: A user with primary role 'student' can access instructor
    resources if they have a contextual 'ta' role for a specific section.
    """
    log_section("TEST 12: Contextual Role Access (TA)")
    s = requests.Session()

    # 1. Login as the TA (Grace Hopper)
    try:
        r_login = s.post(f"{API_URL}/api/login", json=TA_LOGIN)
        if r_login.status_code != 200:
            log_fail("TA login failed", r_login.text)
            return False

        data = r_login.json()

        # 2. Verify Login Response Schema
        if data.get("user_type") != "student":
            log_fail(
                f"TA primary role should be 'student', but got '{data.get('user_type')}'"
            )
            return False

        if data.get("is_ta") is not True:
            log_fail(
                f"Login response missing 'is_ta: true' flag. Got: {data.get('is_ta')}"
            )
            return False

        log_pass(
            "TA login successful, primary role is 'student' with 'is_ta: true' flag."
        )
        ta_gwid = data.get("id")

    except Exception as e:
        log_fail("TA Login Exception", str(e))
        return False

    # 3. Verify Section Access
    try:
        r_sections = s.get(f"{API_URL}/api/sections/{ta_gwid}")
        if r_sections.status_code != 200:
            log_fail("Failed to fetch sections for TA", r_sections.text)
            return False

        sections = r_sections.json().get("sections", [])

        # 4. Assert Correct Permissions
        if len(sections) != 1:
            log_fail(
                f"TA should only have access to 1 section, but got {len(sections)}"
            )
            return False

        if sections[0].get("course_name") == "Operating Systems":
            log_pass("TA correctly has access to 'Operating Systems' section.")
        else:
            log_fail("TA has access to the wrong section.", sections[0])
            return False

    except Exception as e:
        log_fail("TA Section Fetch Exception", str(e))
        return False

    return True


def test_13_permissions_in_login_response():
    """
    Verifies Law #7: Login response must contain a 'permissions' array
    that correctly distinguishes between an instructor and a TA.
    """
    log_section("TEST 13: Permissions-Based Access Control")

    # 1. Test Primary Instructor
    try:
        r_prof = requests.post(f"{API_URL}/api/login", json=INSTRUCTOR_LOGIN)
        if r_prof.status_code != 200:
            log_fail("Instructor login failed for permissions check.", r_prof.text)
            return False

        prof_data = r_prof.json()
        prof_perms = prof_data.get("permissions")

        if not isinstance(prof_perms, list):
            log_fail("Instructor response is missing 'permissions' array.")
            return False

        if "course:create" in prof_perms:
            log_pass("Instructor correctly has 'course:create' permission.")
        else:
            log_fail("Instructor is MISSING 'course:create' permission.", prof_perms)
            return False

    except Exception as e:
        log_fail("Instructor permissions check exception.", str(e))
        return False

    # 2. Test Teaching Assistant (TA)
    try:
        r_ta = requests.post(f"{API_URL}/api/login", json=TA_LOGIN)
        if r_ta.status_code != 200:
            log_fail("TA login failed for permissions check.", r_ta.text)
            return False

        ta_data = r_ta.json()
        ta_perms = ta_data.get("permissions")

        if not isinstance(ta_perms, list):
            log_fail("TA response is missing 'permissions' array.")
            return False

        if "course:create" not in ta_perms:
            log_pass("TA correctly DOES NOT have 'course:create' permission.")
        else:
            log_fail(
                "TA has 'course:create' permission. This is a security flaw.", ta_perms
            )
            return False

    except Exception as e:
        log_fail("TA permissions check exception.", str(e))
        return False

    return True


def test_14_user_management_crud():
    """
    Verifies Law #9: Admin Powers. Tests the full lifecycle of a user account:
    Create, Read, Update, and Delete via the admin API.
    """
    log_section("TEST 14: Admin User Management (CRUD Lifecycle)")
    s = requests.Session()
    new_user_gwid = None
    # Use a timestamp to ensure the test user email is always unique
    unique_email = f"test.user.{int(time.time())}@test.com"

    try:
        # 1. SETUP: Authenticate as Admin
        r_login = s.post(f"{API_URL}/api/login", json=ADMIN_LOGIN)
        if r_login.status_code != 200 or r_login.json().get("user_type") != "admin":
            log_fail("Admin login failed, cannot proceed with CRUD test.", r_login.text)
            return False
        log_pass("Admin session authenticated.")

        # 2. CREATE (POST /api/admin/users/)
        create_payload = {
            "first_name": "Test",
            "last_name": "User",
            "email": unique_email,
            "role": "student",
            "password": "temporary_password",
        }
        r_create = s.post(f"{API_URL}/api/admin/users/", json=create_payload)
        if r_create.status_code != 200:
            log_fail(f"CREATE user failed ({r_create.status_code})", r_create.text)
            return False

        new_user_gwid = r_create.json().get("gwid")
        if not new_user_gwid:
            log_fail("CREATE response did not include a GWID.", r_create.json())
            return False
        log_pass(f"CREATE successful. New user GWID: {new_user_gwid}")

        # 3. READ (GET /api/admin/users/) - Verify creation
        r_read = s.get(f"{API_URL}/api/admin/users/")
        all_users = r_read.json()
        found_user = next((u for u in all_users if u["gwid"] == new_user_gwid), None)
        if not found_user:
            log_fail("READ verification failed. Newly created user not found in list.")
            return False
        log_pass("READ verification successful. User is in the global list.")

        # 4. UPDATE (PUT /api/admin/users/{gwid})
        update_payload = {
            "first_name": "UpdatedFirstName",
            "last_name": "User",
            "email": unique_email,
            "role": "student",
        }
        r_update = s.put(
            f"{API_URL}/api/admin/users/{new_user_gwid}", json=update_payload
        )
        if r_update.status_code != 200:
            log_fail(f"UPDATE user failed ({r_update.status_code})", r_update.text)
            return False
        log_pass("UPDATE successful.")

        # 5. VERIFY UPDATE
        r_verify = s.get(f"{API_URL}/api/admin/users/")
        all_users_updated = r_verify.json()
        updated_user = next(
            (u for u in all_users_updated if u["gwid"] == new_user_gwid), None
        )
        if updated_user and updated_user["first_name"] == "UpdatedFirstName":
            log_pass("UPDATE verification successful. Name has changed.")
        else:
            log_fail(
                "UPDATE verification failed. User data did not change.", updated_user
            )
            return False

        # 6. DELETE (DELETE /api/admin/users/{gwid})
        r_delete = s.delete(f"{API_URL}/api/admin/users/{new_user_gwid}")
        if r_delete.status_code != 200:
            log_fail(f"DELETE user failed ({r_delete.status_code})", r_delete.text)
            return False
        log_pass("DELETE successful.")

        # 7. VERIFY DELETE
        r_final_check = s.get(f"{API_URL}/api/admin/users/")
        all_users_final = r_final_check.json()
        deleted_user = next(
            (u for u in all_users_final if u["gwid"] == new_user_gwid), None
        )
        if not deleted_user:
            log_pass("DELETE verification successful. User is no longer in the list.")
        else:
            log_fail("DELETE verification failed. User still exists in the database.")
            return False

        return True

    except Exception as e:
        log_fail("An exception occurred during the CRUD test.", str(e))
        return False


# --- RUNNER ---

if __name__ == "__main__":
    print(f"\n{Colors.HEADER}JEGA BACKEND COMPLIANCE SUITE (PHASE 18){Colors.ENDC}")
    print("Verifying Core APIs, Data Integrity, and Admin User Management.\n")

    if not test_1_health_check():
        sys.exit(1)

    user_gwid = test_2_login_types()
    if not user_gwid:
        sys.exit(1)

    section_id = test_3_section_roster(user_gwid)

    test_4_device_map()

    if section_id:
        test_5_roster_consistency(section_id)

    test_6_system_health()

    if test_7_file_io():  # Only test download if upload succeeded
        test_8_download_access()

    test_9_classroom_mechanics()

    test_10_admin_analytics()

    test_11_admin_file_purge()

    test_12_ta_access_control()

    test_13_permissions_in_login_response()

    test_14_user_management_crud()

    print(f"\n{Colors.HEADER}Test Suite Complete.{Colors.ENDC}")
