#!/bin/bash

config_file_path="backend/config.json"

#This script will set up the application environment

if [ ! -f "${config_file_path}" ]; then
    echo "Creating config.json..."
    touch "${config_file_path}"
    cat << 'EOF' > "${config_file_path}" 
    {
        "environment": "development",
        "allow_prod_wipe": false,
        "directories": {
            "upload": "app/data/instructor_files",
            "student_submissions": "app/data/student_submissions"
        },
        "ansible_user": "USER",
        "ansible_ssh_private_key_file": "PATH_TO_PRIVATE_KEY",
        "con_sql_pass": "PASSWORD",
        "smtp_pass": "PASSWORD",
        "ldap_admin_password": "PASSWORD",
        "deepseek_api_key": "API_KEY"
    }
EOF
else
    echo "Config file already exists. Skipping creation."
fi
