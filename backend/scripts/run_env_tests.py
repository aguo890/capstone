#!/usr/bin/env python3
"""
Environment Test Runner
Runs tests in both development and production modes.
"""
import subprocess
import sys
import os
import time


def run_tests(env_mode, test_script):
    """Run tests in a specific environment mode."""
    print(f"\n{'='*60}")
    print(f"RUNNING TESTS IN {env_mode.upper()} MODE")
    print(f"{'='*60}")

    # Set environment variable
    env = os.environ.copy()
    env["JEGA_ENV"] = env_mode

    try:
        # Start the backend server in the background
        print(f"Starting backend server in {env_mode} mode...")
        server_process = subprocess.Popen(
            ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Wait for server to start
        time.sleep(5)

        # Run the test script
        print(f"Running {test_script}...")
        result = subprocess.run(
            ["python", test_script], env=env, capture_output=True, text=True
        )

        # Stop the server
        server_process.terminate()
        server_process.wait()

        # Print output
        print(result.stdout)
        if result.stderr:
            print(f"STDERR: {result.stderr}")

        print(f"\nExit code: {result.returncode}")
        return result.returncode == 0

    except Exception as e:
        print(f"Error running tests in {env_mode} mode: {e}")
        return False


def main():
    """Main test runner."""
    print("JEGA Environment Switching Test Suite")
    print("This will test both development and production modes.")

    # Test development mode
    dev_success = run_tests("development", "backend/backend_health_check.py")

    if dev_success:
        print(f"\n{'✓'*20} DEVELOPMENT MODE PASSED {'✓'*20}")
    else:
        print(f"\n{'✗'*20} DEVELOPMENT MODE FAILED {'✗'*20}")

    # Wait a moment
    time.sleep(2)

    # Test production mode
    prod_success = run_tests("production", "backend/production_health_check.py")

    if prod_success:
        print(f"\n{'✓'*20} PRODUCTION MODE PASSED {'✓'*20}")
    else:
        print(f"\n{'✗'*20} PRODUCTION MODE FAILED {'✗'*20}")

    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    print(f"Development Mode: {'PASS ✓' if dev_success else 'FAIL ✗'}")
    print(f"Production Mode:  {'PASS ✓' if prod_success else 'FAIL ✗'}")
    print(f"Overall:          {'PASS ✓' if dev_success and prod_success else 'FAIL ✗'}")
    print(f"{'='*60}")

    if dev_success and prod_success:
        print("\n🎉 ALL ENVIRONMENT TESTS PASSED!")
        print("The system correctly switches between dev and prod modes.")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
