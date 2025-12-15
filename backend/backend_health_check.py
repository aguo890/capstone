import requests
import sys
import time
import json

# --- CONFIGURATION ---
API_URL = "http://127.0.0.1:8000"

# PHASE 1 ADMIN (The Real User - Aguo)
REAL_ADMIN = {
    "email": "aguo890@gwmail.gwu.edu",
    "password": "hardtoguesspassword",
    "gwid": "G33870729",
}

# PHASE 3 ADMIN (The Seeded Test User - Prof)
SEED_ADMIN = {
    "email": "prof@test.com",
    "password": "hardtoguesspassword",
    "gwid": "G88888888",
}

# TEST ACTORS
TEST_STUDENT = {
    "gwid": "G99900001",
    "email": "auto.student@test.com",
    "password": "hardtoguesspassword",
    "first_name": "Auto",
    "last_name": "Student",
    "user_type": "student",
}

TEST_TA = {
    "gwid": "G99900002",
    "email": "auto.ta@test.com",
    "password": "hardtoguesspassword",
    "first_name": "Auto",
    "last_name": "Assistant",
    "user_type": "student",  # Created as student, promoted later
}


# --- UTILITIES ---
class Colors:
    HEADER = "\033[95m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"


def log_phase(title):
    print(f"\n{Colors.HEADER}##################################################")
    print(f"   {title}")
    print(f"##################################################{Colors.ENDC}\n")


def log_section(title):
    print(f"\n{Colors.HEADER}=== {title} ==={Colors.ENDC}")


def log_pass(msg):
    print(f"{Colors.OKGREEN}✓ PASS:{Colors.ENDC} {msg}")


def log_fail(msg, detail=None):
    print(f"{Colors.FAIL}✗ FAIL:{Colors.ENDC} {msg}")
    if detail:
        print(f"  {Colors.WARNING}» DEBUG:{Colors.ENDC} {detail}")


def get_auth_token(user_creds):
    """
    Tries to get a token/user object via /api/finalize-login.
    """
    try:
        r = requests.post(
            f"{API_URL}/api/finalize-login",
            json={"email": user_creds["email"], "password": user_creds["password"]},
        )
        if r.status_code == 200:
            return r.json()
        elif r.status_code == 401:
            return None
    except Exception as e:
        print(f"      [DEBUG] Connection Error: {e}")
        return None
    return None


# --- TESTS ---


def test_1_connectivity(user_creds):
    log_section("TEST 1: Connectivity & Auth")
    try:
        r = requests.get(f"{API_URL}/")
        if r.status_code != 200:
            log_fail("Server returned error on root.")
            return False
    except:
        log_fail("Connection refused.")
        return False

    user = get_auth_token(user_creds)
    if user:
        log_pass(f"Authenticated as: {user['first_name']} ({user['email']})")
        return True
    else:
        log_fail(f"Login failed for {user_creds['email']}.")
        return False


def test_2_user_crud(user_creds):
    log_section("TEST 2: Create Test Users")
    # Clean slate
    requests.delete(f"{API_URL}/api/admin/users/{TEST_STUDENT['gwid']}")
    requests.delete(f"{API_URL}/api/admin/users/{TEST_TA['gwid']}")

    r_s = requests.post(f"{API_URL}/api/admin/users/", json=TEST_STUDENT)
    r_t = requests.post(f"{API_URL}/api/admin/users/", json=TEST_TA)

    if r_s.status_code in [200, 201] and r_t.status_code in [200, 201]:
        log_pass("Created Test Student and Test TA.")
        return True
    else:
        log_fail("User creation failed.", r_s.text)
        return False


def test_3_enrollment(admin_gwid):
    log_section("TEST 3: Enrollment")
    r = requests.get(f"{API_URL}/api/sections/{admin_gwid}")
    sections = r.json().get("sections", [])
    if not sections:
        log_fail(f"No sections found for {admin_gwid}.")
        return None

    target_section = sections[0]["section_id"]
    log_pass(f"Targeting Section ID: {target_section}")

    # Enroll Student
    requests.post(
        f"{API_URL}/api/sections/{target_section}/enroll",
        json={"email": TEST_STUDENT["email"]},
    )
    # Enroll TA (initially as student)
    requests.post(
        f"{API_URL}/api/sections/{target_section}/enroll",
        json={"email": TEST_TA["email"]},
    )

    log_pass("Enrollment requests sent.")
    return target_section


def test_4_promotion(section_id):
    log_section("TEST 4: TA Promotion (Audit Trigger)")

    # Promote the user to TA
    payload = {"student_gwid": TEST_TA["gwid"]}
    r = requests.post(f"{API_URL}/api/sections/{section_id}/promote", json=payload)

    if r.status_code == 200:
        log_pass(f"Promoted {TEST_TA['gwid']} to TA in section {section_id}.")
        return True
    else:
        log_fail("Promotion failed.", r.text)
        return False


def test_7_file_io_strict(section_id):
    log_section("TEST 7: Strict File I/O")

    filename = f"audit_test_{int(time.time())}.txt"
    files = {"files": (filename, "Audit content", "text/plain")}
    data = {"email": TEST_STUDENT["email"], "section_id": section_id}

    r_up = requests.post(f"{API_URL}/api/upload/student", files=files, data=data)
    if r_up.status_code == 200:
        log_pass("Student Upload Success.")
    else:
        log_fail("Student Upload Failed.")
        return False

    # Verify List
    r_list = requests.get(f"{API_URL}/api/files/student?section_id={section_id}")
    target = next(
        (s for s in r_list.json() if s["original_filename"] == filename), None
    )

    if target:
        log_pass("Submission visible in Section List.")
        return True
    return False


def test_10_cleanup():
    log_section("TEST 10: Cleanup (Triggering Delete Logs)")
    # Deleting users should trigger USER_DELETE logs
    requests.delete(f"{API_URL}/api/admin/users/{TEST_STUDENT['gwid']}")
    requests.delete(f"{API_URL}/api/admin/users/{TEST_TA['gwid']}")
    # Purging files triggers PURGE_FILES logs
    requests.post(f"{API_URL}/api/admin/actions/purge_all_files")
    log_pass("Cleanup Complete.")


def test_11_audit_verification():
    log_section("TEST 11: AUDIT LOG VERIFICATION (Phase 14)")

    # Admin Data Explorer Endpoint (Whitelisted table: audit_logs)
    r = requests.get(f"{API_URL}/api/admin/data/audit_logs")

    if r.status_code != 200:
        log_fail("Could not fetch audit logs.", r.text)
        return

    logs = r.json()
    if not logs:
        log_fail("Audit log table is empty.")
        return

    print(f"      [INFO] Found {len(logs)} total audit entries.")

    # Check for specific actions we just performed
    found_promote = False
    found_delete = False
    found_purge = False

    for entry in logs:
        action = entry.get("action_type")
        target = entry.get("target_gwid")

        if action == "TA_PROMOTE" and target == TEST_TA["gwid"]:
            found_promote = True
        if action == "USER_DELETE" and target == TEST_STUDENT["gwid"]:
            found_delete = True
        if action == "PURGE_FILES" or action == "PURGE_SUBMISSIONS":
            found_purge = True

    if found_promote:
        log_pass("Found Log: TA_PROMOTE")
    else:
        log_fail("Missing Log: TA_PROMOTE")

    if found_delete:
        log_pass("Found Log: USER_DELETE")
    else:
        log_fail("Missing Log: USER_DELETE")

    if found_purge:
        log_pass("Found Log: PURGE_FILES")
    else:
        log_fail("Missing Log: PURGE_FILES")


# --- MAIN RUNNER ---

import sys

# Ensure database.py can be imported if running locally for seeding
sys.path.append(".")
try:
    import database
except:
    pass

if __name__ == "__main__":
    print(f"\n{Colors.HEADER}JEGA COMPLIANCE & AUDIT SUITE (Phase 14.0){Colors.ENDC}")

    # -------------------------------------------
    # PHASE 2: SEEDING (Dev Mode)
    # -------------------------------------------
    log_phase("PHASE 2: ACTIVATING DEV SEED")
    print("Injecting Seed Data via Python Driver...")
    try:
        conn = database.get_db_connection()
        database.seed_development_data(conn)
        conn.close()
        log_pass("Database Seeded Successfully.")
    except Exception as e:
        log_fail("Seeding Failed", str(e))
        # Proceeding anyway as simple auth might work

    # -------------------------------------------
    # PHASE 3: EXECUTION (User: prof@test.com)
    # -------------------------------------------
    log_phase("PHASE 3: FUNCTIONAL & AUDIT TESTS")

    if test_1_connectivity(SEED_ADMIN):
        if test_2_user_crud(SEED_ADMIN):
            sid = test_3_enrollment(SEED_ADMIN["gwid"])
            if sid:
                test_4_promotion(sid)  # <--- Triggers Log 1
                test_7_file_io_strict(sid)
                test_10_cleanup()  # <--- Triggers Logs 2 & 3
                test_11_audit_verification()  # <--- VERIFIES LOGS

    print(f"\n{Colors.HEADER}AUDIT COMPLIANCE CHECK COMPLETE.{Colors.ENDC}")
