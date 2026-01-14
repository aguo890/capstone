import sys
import os
from pathlib import Path

# Setup path to import backend app
# Script is in scripts/, so parent is root. Backend is in backend/
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR / "backend"))

try:
    from dotenv import load_dotenv
    # Load backend .env file
    load_dotenv(ROOT_DIR / "backend" / ".env")
    
    from app.core import config
    from app.core.database import get_db_connection
    from app.crud.admin_crud import purge_all_system_files
except ImportError as e:
    print(f"Error importing app modules: {e}")
    sys.exit(1)

def main():
    # 1. SAFETY CHECK
    if not config.IS_DEV:
        print("CRITICAL ERROR: Cannot run purge in production environment.")
        print(f"Current Environment: {config.JEGA_ENV}")
        sys.exit(1)

    print("Starting system-wide data purge...")

    # 2. Setup Database Connection
    try:
        conn = get_db_connection()
        if not conn:
            print("Error: Could not connect to database.")
            sys.exit(1)

        # 3. Define System Actor
        admin_actor_id = "SYSTEM_CLEAN_SCRIPT"

        # 4. Invoke the destructive CRUD operation
        result = purge_all_system_files(conn, actor_gwid=admin_actor_id)
        
        conn.close()

        if result.get("success"):
            print("SUCCESS: System purge complete.")
            print(result.get("message"))
        else:
            print(f"ERROR: Purge failed. Message: {result.get('message')}")
            sys.exit(1)

    except Exception as e:
        print(f"ERROR: Purge script failed with exception: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
