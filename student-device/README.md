# Teaching Lab Image Setup

This guide explains how to configure and set up the Teaching Lab image. After following this guide, you will have a `setup.sh` script that can be used to set up the Teaching Lab image on a target machine.

## Features
- [x] Install system packages using `dnf`
- [x] Install Visual Studio Code extensions
- [x] Create a home template for the student account that is used to initialize the student account on login
- [x] Automatically archive changed files in the student home directory on logout
- [x] Copy additional files to specific locations, including executable files
- [x] Prohibit certain applications from being used by students
- [x] Create a manifest of the device hardware UUID (`system-serial-number`) and networking addresses
- [x] Run additional arbitrary commands as part of the setup process
- [x] Prohibits students from modifying network settings

## Prerequisites

- [UV](https://docs.astral.sh/uv/)
- [just](https://github.com/casey/just)
- Python
- Fedora installed on the target machine(s) with SSH access enabled

---

## Setting Up the Project

1. Clone the repository:
    ```bash
    git clone <repository-url>
    cd teaching-lab
    ```

2. Install dependencies using UV:
    ```bash
    uv install
    ```

---

## Configuring `config.toml`

The `config.toml` file is used to define the configuration settings for the ephemeral student account. See [`config.toml`](config.toml) for an example configuration.

**Notes:**

- Ensure paths and commands are valid for your system setup.
- Modify the configuration as needed to suit your environment and requirements.

### `[general]`
This section contains general settings for the project.

- `template_dir`: Path to the directory containing the home template (on the target machine).
  
    Example: `/opt/home_template`

- `archive_dir`: Directory where assessment archives are stored (on the target machine).
    
    Example: `/var/log/assessment_archives`

- `student_user`: Default username for student accounts.

    Example: `student`

- `template_tar`: Relative path (from `setup.sh`) to the tarball containing the home template.

    Example: `home_template.tar.gz`

- `template_strip`: Number of leading components to strip from file paths when extracting the tarball. (This is useful if the tarball is of an entire directory.)
  
    Example: `1`

### `[clientpiece]`
This section contains settings related to the `clientpiece` application, which is used for local submission of student work. If you omit this section, the `clientpiece` application will not be configured.

- `local_submission_url`: URL for the local submission service.

    Example: `http://localghost:8088/submit`

- `clientpiece_repo_path`: Path to the clientpiece repository (if applicable). This is used to build the clientpiece application.

    Example: `~/Git/clientpiece`

### `[dnf_packages]`
Specifies the list of system packages to be installed using the dnf package manager.

- `packages`: A list of package names.

    Example:
    ```toml
    packages = [
        "cmake",
        "code",
        "firefox",
        "gcc",
        "gdb",
        "git",
        "java-17-openjdk-devel",
        "make",
        "python3",
        "python3-virtualenv",
        "valgrind"
    ]
    ```

### [code_extensions]
Defines the Visual Studio Code extensions to be installed.

- `extensions`: A list of extension IDs. 
  
    Example:
    ```toml
    extensions = [
        "ms-python.debugpy",
        "ms-python.python",
        "ms-python.vscode-pylance",
        "ms-toolsai.jupyter",
        "ms-vscode.cpptools",
        "redhat.java",
        "vscjava.vscode-gradle",
        "vscjava.vscode-java-debug",
        "vscjava.vscode-java-dependency",
        "vscjava.vscode-java-pack",
        "vscjava.vscode-java-test",
        "vscjava.vscode-maven"
    ]
    ```

### `[applications]`
Lists applications that should be prohibited from being installed or used.

- `to_prohibit`: A list of application names.

    Example:
    ```toml
    to_prohibit = [
        "gnome-boxes",
        "gnome-calculator",
        "gnome-calendar",
        "gnome-clocks",
        "gnome-connections",
        "gnome-contacts",
        "gnome-disks",
        "gnome-maps",
        "gnome-software",
        "gnome-tour",
        "gnome-weather",
        "libreoffice",
        "rhythmbox"
    ]
    ```

### `[additional_files]`
Specifies additional files to be copied to specific locations.

- `files`: A list of file objects, each containing:
    - `destination`: Path where the file should be placed.
    - `source`: Path to the source file.
    - `executable`: Boolean indicating if the file should be executable (i.e., `chmod +x`).

    Example:
    ```toml
    files = [
        { "destination" = "/opt/home_template/.config/Code/User/settings.json", "source" = "files/vscode_settings.json", "executable" = false }
    ]
    ```

### `[additional_commands]`
Defines additional shell commands to be executed after the main setup.

- `commands`: A list of shell commands.

    Example:
    ```toml
    commands = [
        "curl -LsSf https://astral.sh/uv/install.sh | sudo UV_INSTALL_DIR=/usr/local/bin sh" # install UV system-wide
    ]
    ```

---

## Keys

Two keys are necessary for setup:

- A private key in `manifest_gen.sh` for secure copying of manifest data to the server
- A public key in `auth_setup.sh` for remote administration of workstations

By default, no keys are provided, and you must add them.

## Building your setup script

Building the setup script is quick. Once your `config.toml` file is ready, simply run `just` or `just build` (the default recipe) in the root directory of the project:

```console
$ just
> just _build-clientpiece
> Resolved 20 packages in 3ms
> uv run build.py
> Build completed successfully! You can now copy your home template tar to your image as well as setup.sh and and run it to set up the environment.
```

This will create a `setup.sh` script. This script contains all the necessary commands to set up the Teaching Lab image on a target machine.

---

## Deploying to Target Machines

Once you have the `setup.sh` script, you can deploy it to your target machine.

1. Ensure your target machine(s) have a recent version of Fedora installed and SSH access enabled.
2. Copy the `setup.sh` script and your `home_template` tarball to the target machine:
    ```bash
    scp setup.sh user@machine:/path/to/target
    scp home_template.tar.gz user@machine:/path/to/target
    ```
3. Ensure the `setup.sh` script is executable:
    ```bash
    chmod +x setup.sh
    ```
4. Run the setup script with root privileges:
    ```bash
    sudo bash setup.sh
    ```
    Note that this script may take some time to complete, as it installs all the necessary packages and configurations.
5. Once the script has completed running, it is recommended you reboot the machine and then log in to the student account to verify everything is working as expected.

## Known issues and limitations

- There is no built-in mechanism to record who the student is. As such, keeping track of student $\lrarr$ machine assignments is left to the user and should be done outside of this script.
   - An initial attempt to do this was using the [files/verify_user.sh](files/verify_user.sh) script, but this was not successful yet (mostly due to issues getting the prompts to display after login and securely save the entered information). The script is left in place for reference.
- The setup script is designed for Fedora-based systems and was tested with Fedora Workstation 41 and 42. It may not work on other distributions or versions without modification.
- The setup script requires root privileges to install packages and make system-wide changes. Ensure you have the necessary permissions before running the script.
- The script may take a while to run, depending on the speed of your internet connection and the performance of the target machine.
- The script does not currently handle all errors gracefully. If an error occurs during the setup process, it may leave the system in an inconsistent state. It is recommended to review the output of the script for any errors and address them as needed.
    - If you're able to resolve the issue, re-run the script afterwards to attempt to complete the setup.
    