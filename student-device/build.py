import os

import toml

# Load configuration
config = toml.load("config.toml")

TEMPLATE_DIR = config["general"]["template_dir"]
ARCHIVE_DIR = config["general"]["archive_dir"]
STUDENT_USER = config["general"]["student_user"]
template_tar = config["general"]["template_tar"]
template_strip = config["general"].get("template_strip", 0)
dnf_packages = config["dnf_packages"]["packages"]
code_extensions = config["code_extensions"]["extensions"]
to_prohibit = config["applications"]["to_prohibit"]
additional_files = config.get("additional_files", {}).get("files", [])
additional_commands = config.get("additional_commands", {}).get("commands", [])

clientpiece_enabled = True if "clientpiece" in config else False
localsubmission_url = config.get("clientpiece", {}).get("local_submission_url", None)
clientpiece_repo_path = config.get("clientpiece", {}).get("clientpiece_repo_path", None)

SETUP_SCRIPT_PATH = "setup.sh"


def copy_files(files_to_create):
    for file in files_to_create:
        # Create the destination directory if it doesn't exist
        setup_script.write(f"mkdir -p $(dirname {file['destination']})\n")

        setup_script.write(f"cat << 'EOF' > {file['destination']}\n")
        with open(file["source"], "r") as src:
            content = src.read().replace("{{STUDENT_USER}}", STUDENT_USER)
            content = content.replace("{{HOME_TEMPLATE}}", TEMPLATE_DIR)
            content = content.replace("{{ARCHIVE_DIR}}", ARCHIVE_DIR)
            setup_script.write(content)
        setup_script.write("\nEOF\n\n")

        # Make the destination file executable
        if file["executable"]:
            setup_script.write(f"chmod +x {file['destination']}\n")


files_to_create = [
    {"destination": "/opt/archive_home.sh", "source": "files/archive_home.sh", "executable": True},
    {"destination": "/opt/reset_home.sh", "source": "files/reset_home.sh", "executable": True},
    # { # TODO: uncomment when verify_user.sh is ready
    #     "destination": "/opt/verify_user.sh",
    #     "source": "files/verify_user.sh",
    #     "executable": True
    # },
    {
        "destination": "/etc/polkit-1/rules.d/disable-network.rules",
        "source": "files/disable-network.rules",
        "executable": False,
    },
    {
        "destination": "/etc/gdm/PostSession/Default",
        "source": "files/gdm_postsession.sh",
        "executable": True,
    },
    {
        "destination": "/etc/gdm/PostLogin/Default",
        "source": "files/gdm_postlogin.sh",
        "executable": True,
    },
    {"destination": "/opt/manifest_gen.sh", "source": "files/manifest_gen.sh", "executable": True},
]

if clientpiece_enabled:
    files_to_create.append(
        {
            "destination": "/opt/submit/submit_build.sh",
            "source": "files/submit_build.sh",
            "executable": True,
        }
    )
    files_to_create.append(
        {
            "destination": "/opt/submit/main.py",
            "source": "files/submit_main.py",
            "executable": False,
        }
    )
    files_to_create.append(
        {
            "destination": "/opt/submit/requirements.txt",
            "source": "files/submit_requirements.txt",
            "executable": False,
        }
    )

# Remove existing setup.sh if it exists
if os.path.exists(SETUP_SCRIPT_PATH):
    os.remove(SETUP_SCRIPT_PATH)

# Generate setup.sh script
with open(SETUP_SCRIPT_PATH, "w") as setup_script:
    setup_script.write("#!/bin/bash\n\n")

    # Ensure the template directory exists
    if not os.path.exists(TEMPLATE_DIR):
        setup_script.write(f"mkdir -p {TEMPLATE_DIR}\n")

    # Extract the template tar file to the template directory
    setup_script.write(f"if [ -f {template_tar} ]; then\n")
    setup_script.write(
        f"    tar -xf {template_tar} -C {TEMPLATE_DIR} --strip-components={template_strip}\n"
    )
    setup_script.write("else\n")
    setup_script.write(f"    echo 'Template tar file {template_tar} not found.'\n")
    setup_script.write("    exit 1\n")
    setup_script.write("fi\n")
    setup_script.write(
        f"echo 'Template directory created and extracted. Add additional files to {TEMPLATE_DIR}.'\n"
    )

    # Change ownership of the template directory to the root user
    setup_script.write(f"chown -R root:root {TEMPLATE_DIR}\n")

    copy_files(files_to_create)

    # Remove user if it already exists
    setup_script.write(f'if id "{STUDENT_USER}" &>/dev/null; then\n')
    setup_script.write(f"    sudo userdel -r {STUDENT_USER}\n")
    setup_script.write("fi\n")

    # Add user
    setup_script.write(f"useradd -m -s /bin/bash {STUDENT_USER}\n")

    # Set password to empty
    setup_script.write(f"sudo passwd -d {STUDENT_USER}\n")

    # Disable control center
    setup_script.write(f"sudo setfacl -m g:{STUDENT_USER}:- -R /usr/bin/gnome-control-center\n")

    # Add Microsoft repository key for VSCode
    if "code" in dnf_packages:
        setup_script.write("sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc\n")
        setup_script.write(
            'echo -e "[code]\\nname=Visual Studio Code\\nbaseurl=https://packages.microsoft.com/yumrepos/vscode\\nenabled=1\\nautorefresh=1\\ntype=rpm-md\\ngpgcheck=1\\ngpgkey=https://packages.microsoft.com/keys/microsoft.asc" | sudo tee /etc/yum.repos.d/vscode.repo > /dev/null\n'
        )

    # Upgrade dnf
    setup_script.write("sudo dnf upgrade -y\n")

    # Install dnf packages
    setup_script.write("sudo dnf install -y ")
    setup_script.write(" ".join(dnf_packages) + "\n")

    # Install VSCode extensions to the .vscode directory in the template_dir
    if len(code_extensions) != 0:
        # Clear any existing extensions
        setup_script.write(f"sudo rm -rf /home/{STUDENT_USER}/.vscode/extensions/\n")
        setup_script.write(f"sudo rm -rf {TEMPLATE_DIR}/.vscode/extensions/\n")
        setup_script.write(f"sudo mkdir -p {TEMPLATE_DIR}/.vscode/extensions\n")

        # Install VSCode extensions for the student user
        setup_script.write(f'su {STUDENT_USER} -c "code --install-extension ')
        setup_script.write(" --install-extension ".join(code_extensions) + '"\n')

        # Move the .vscode/extensions directory to the template_dir
        setup_script.write(
            f"sudo mv /home/{STUDENT_USER}/.vscode/extensions/ {TEMPLATE_DIR}/.vscode\n"
        )

        # Change ownership of the .vscode directory to the root user
        setup_script.write(f"sudo chown -R root:root {TEMPLATE_DIR}/.vscode\n")

    # Prevent student user from using to_prohibit applications
    for app in to_prohibit:
        setup_script.write(f"sudo setfacl -m g:{STUDENT_USER}:- -R /usr/bin/{app}\n")

    # Run the manifest_gen.sh script
    setup_script.write("sudo /opt/manifest_gen.sh\n")

    # Echo where to find the manifest
    setup_script.write('echo "Manifest generated at manifest.json"\n')

    copy_files(additional_files)

    # Run the reset_home.sh script to set up the home directory
    setup_script.write(f'sudo /opt/reset_home.sh "{STUDENT_USER}"\n')

    if clientpiece_enabled:
        # Create the /var/clientpiece_config.toml file
        setup_script.write("cat << 'EOF' > /var/clientpiece_config.toml\n")
        setup_script.write(f'submit_url = "{localsubmission_url}"\n')
        setup_script.write("EOF\n\n")

        # Create virtual environment for submit script
        setup_script.write("python3 -m venv /opt/submit/venv\n")

        # Install requirements in virtual environment
        setup_script.write(
            "source /opt/submit/venv/bin/activate && pip install --disable-pip-version-check -q -r /opt/submit/requirements.txt\n"
        )

        # Build the submit script binary
        setup_script.write("/opt/submit/submit_build.sh\n")

        # Create symlink in /usr/bin for global access
        setup_script.write("ln -sf /opt/local_submit/submit /usr/bin/submit\n")

    # Add additional commands
    for command in additional_commands:
        setup_script.write(command + "\n")

    # Restart polkit service
    setup_script.write("sudo systemctl restart polkit\n")

    # Restart gdm service
    setup_script.write("sudo systemctl restart gdm\n")

# Make setup.sh executable
os.chmod(SETUP_SCRIPT_PATH, 0o755)
