import os
import csv
import json
import io
from fastapi import UploadFile

async def read_csv_to_dictionary(file: UploadFile):
    # Reset file pointer to the beginning
    await file.seek(0)
    contents = await file.read()
    decoded_content = contents.decode("utf-8")

    csv_file = io.StringIO(decoded_content)
    rows = list(csv.DictReader(csv_file))
    return rows


def read_json_config(filename) -> dict:
    with open(filename, 'r', encoding='utf-8') as json_file:
        config = json.load(json_file)
    return config


async def create_ansible_inventory(file: UploadFile) -> dict:
    json_filename = "/app/config.json"

    ip_rows = await read_csv_to_dictionary(file)
    config = read_json_config(json_filename)

    ansible_user = config.get('ansible_user', 'admin')
    ansible_ssh_key = config.get('ansible_ssh_private_key_file', '')
    group_name = 'clients'
    output_path = config.get('ansible_inventory_path', '/etc/ansible/hosts')

    inventory_content = f"[{group_name}]\n"

    for row in ip_rows:
        ip = row["Device IP"]
        inventory_content += f'{ip} ansible_user="{ansible_user}" ansible_ssh_private_key_file="{ansible_ssh_key}"\n'

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(inventory_content)
        return {"success": True, "message": "Inventory created successfully"}
    except PermissionError:
        return {"success": False, "message": "Permission denied"}
    except Exception as e:
        return {"success": False, "message": str(e)}
