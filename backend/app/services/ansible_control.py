import subprocess

def restart_all_devices():

    try:
        subprocess.run(
            ["ansible-playbook", "-i", "scripts/ansible/inventory/hosts", "scripts/ansible/playbooks/reboot_devices.yml"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as e:
        return {"success": False, "message": f"Failed to restart devices: {e.stderr}"}

    return {"success": True, "message": "All devices restarted successfully."}