#!/bin/bash

mkdir -p /opt/home_template
if [ -f home_template.tar.gz ]; then
    tar -xf home_template.tar.gz -C /opt/home_template --strip-components=1
else
    echo 'Template tar file home_template.tar.gz not found.'
    exit 1
fi
echo 'Template directory created and extracted. Add additional files to /opt/home_template.'
chown -R root:root /opt/home_template
mkdir -p $(dirname /opt/archive_home.sh)
cat << 'EOF' > /opt/archive_home.sh
#!/bin/bash

# Archive the home directory of a user
# Usage: ./archive_home.sh <username>
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostSession/Default as `/opt/archive_home.sh $USER`

ARCHIVE_DIR="/var/log/assessment_archives"
DEFAULT_HOME="/opt/home_template"
USER="$1"
USER_HOME="/home/$USER"
TIMESTAMP=$(date +%F_%H-%M-%S)
CHANGED_FILES="/tmp/changed_files_$USER"

# Exit if no user is provided or if it's not student
if [ -z "$USER" ] || [ "$USER" == "admin" ]; then
    exit 0
fi

mkdir -p "$ARCHIVE_DIR" "$CHANGED_FILES" # Ensure directories exist

# Use diff to find new or changed files
diff -qr "$DEFAULT_HOME" "$USER_HOME" | while read -r line; do
    if [[ $line == "Only in "* ]]; then
        # Example: Only in /home/$USER/path: filename
        DIR_PATH=$(echo "$line" | cut -d':' -f1 | cut -d' ' -f3-)
        FILE_NAME=$(echo "$line" | cut -d':' -f2 | xargs)

        # Skip files only in template dir
        if [[ "$DIR_PATH" == "$STUDENT_DIR"* ]]; then
            SRC_PATH="$DIR_PATH/$FILE_NAME"
            REL_PATH="${SRC_PATH#$STUDENT_DIR/}"
            DEST_PATH="$CHANGED_FILES/$REL_PATH"

            mkdir -p "$(dirname "$DEST_PATH")"
            cp -a "$SRC_PATH" "$DEST_PATH"
        fi

    elif [[ $line == "Files "* && $line == *" differ" ]]; then
        # Example: Files /opt/home_template/foo and /home/$USER/foo differ
        STUDENT_FILE=$(echo "$line" | awk '{print $4}')
        REL_PATH="${STUDENT_FILE#$STUDENT_DIR/}"
        DEST_PATH="$CHANGED_FILES/$REL_PATH"

        mkdir -p "$(dirname "$DEST_PATH")"
        cp -a "$STUDENT_FILE" "$DEST_PATH"
    fi
done

# Remove any empty directories
find "$CHANGED_FILES" -type d -empty -delete

# If there are any changed files, create a tarball
if [ "$(ls -A "$CHANGED_FILES")" ]; then
    tar -czf "$ARCHIVE_DIR/${USER}_home_$TIMESTAMP.tar.gz" -C "$CHANGED_FILES" .
fi

# Clean up temporary files
rm -rf "$CHANGED_FILES"

EOF

chmod +x /opt/archive_home.sh
mkdir -p $(dirname /opt/reset_home.sh)
cat << 'EOF' > /opt/reset_home.sh
#!/bin/bash

DEFAULT_HOME="/opt/home_template"
USER="$1"
USER_HOME="/home/$USER"

if [ "$USER" = "admin" ]; then
    exit 0
fi

# Only operate if home already exists
if [ -d "$USER_HOME" ]; then

    # Restore template
    rsync -a --delete "$DEFAULT_HOME/" "$USER_HOME/"
    # Fix ownership
    chown -R "$USER:student" "$USER_HOME"
fi
EOF

chmod +x /opt/reset_home.sh
mkdir -p $(dirname /opt/login.py)
cat << 'EOF' > /opt/login.py
# Send a login POST request
# to the server
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostLogin/Default as `python3 /opt/login.py`

import requests
import uuid
import socket
import platform
import os
from datetime import datetime

def get_mac_address():

    #grab mac address
    mac_int = uuid.getnode()

    #conver to HEX
    mac_hex = f"{mac_int:012x}"

    #format
    mac_address = ":".join(mac_hex[i:i+2] for i in range(0, 12, 2))

    return mac_address.upper()

def get_ip_address():
    hostname = socket.gethostname()
    return socket.gethostbyname(hostname)

def get_device_name():
    return platform.node()

def get_student_gwid():
    return os.getenv("USER") or os.getenv("USERNAME")

url = "http://192.168.0.54:8001/api/lab/devices/uplink"

payload = {
    "action": "login",
    "mac_address": get_mac_address(),
    "ip_address": get_ip_address(),
    "student_gwid": get_student_gwid(),
    "device": get_device_name(),
    "login_time": datetime.now().isoformat()
}

response = requests.post(url, json=payload)
print(response.status_code)
print(response.json())

EOF

mkdir -p $(dirname /opt/logout.py)
cat << 'EOF' > /opt/logout.py
# Send a logout POST request
# to the server
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostLogin/Default as `python3 /opt/logout.py`

import requests
import uuid
import socket
import platform
import os
from datetime import datetime

def get_mac_address():

    #grab mac address
    mac_int = uuid.getnode()

    #conver to HEX
    mac_hex = f"{mac_int:012x}"


    #format
    mac_address = ":".join(mac_hex[i:i+2] for i in range(0, 12, 2))

    return mac_address.upper()

def get_ip_address():
    hostname = socket.gethostname()
    return socket.gethostbyname(hostname)

def get_device_name():
    return platform.node()

def get_student_gwid():
    return os.getenv("USER") or os.getenv("USERNAME")

url = "http://192.168.0.54:8001/api/lab/devices/uplink"

payload = {
    "action": "logout",
    "mac_address": get_mac_address(),
    "ip_address": get_ip_address(),
    "student_gwid": get_student_gwid(),
    "device": get_device_name(),
    "logout_time": datetime.now().isoformat()
}

response = requests.post(url, json=payload)
print(response.status_code)
print(response.json())

EOF

#Setup Clientside LDAP
echo "=============================="
echo " Starting LDAP Client Setup"
echo "=============================="

# Check if ldap-cert.crt exists, if it doesn't skip ldap setup
if [ ! -f ldap-cert.crt ]; then
    echo "WARNING: ldap-cert.crt not found. Skipping LDAP client setup."
    echo "=============================="
    echo " LDAP Client Setup SKIPPED"
    echo "=============================="
else
    echo "[1/9] Installing required packages..."
    dnf -y install openldap-clients sssd sssd-ldap oddjob-mkhomedir
    echo "✔ Packages installed"

    echo "[2/9] Switching authentication provider to SSSD..."
    authselect select sssd with-mkhomedir --force
    echo "✔ Authentication provider switched"

    echo "[3/10] Configure mkhomedir"
    cat << 'EOF' > /etc/oddjobd.conf.d/oddjobd-mkhomedir.conf
<?xml version="1.0"?>

<!-- This configuration file snippet controls the oddjob daemon.  It
     provides access to mkhomedir functionality via a service named
     "com.redhat.oddjob_mkhomedir", which exposes a single object
     ("/").
     The object allows the root user to call any of the standard D-Bus
     introspection interface's methods (these are implemented by
     oddjobd itself), and also defines an interface named
     "com.redhat.oddjob_mkhomedir", which provides two methods.  -->

<oddjobconfig>

  <service name="com.redhat.oddjob_mkhomedir">

    <object name="/">

      <interface name="org.freedesktop.DBus.Introspectable">

        <allow min_uid="0" max_uid="0"/>
        <!-- <method name="Introspect"/> -->

      </interface>

      <interface name="com.redhat.oddjob_mkhomedir">

        <method name="mkmyhomedir">
          <helper exec="/usr/libexec/oddjob/mkhomedir"
                  arguments="0"
                  prepend_user_name="yes"/>
          <!-- no acl entries -> not allowed for anyone -->
        </method>

        <method name="mkhomedirfor">
          <helper exec="/usr/libexec/oddjob/mkhomedir"
                  arguments="1"/>
          <allow user="root"/>
        </method>

      </interface>

    </object>

  </service>

</oddjobconfig>
EOF
    echo "✔ mkhomedir configured"

    echo "[4/10] Installing CA certificate..."
    cp ldap-cert.crt /etc/pki/ca-trust/source/anchors/
    echo "✔ Certificate moved"

    echo "[5/10] Updating system CA trust..."
    update-ca-trust extract
    echo "✔ CA trust updated"

    echo "[6/10] Writing SSSD configuration..."
    cat << 'EOF' > /etc/sssd/sssd.conf
[domain/default]
id_provider = ldap
autofs_provider = ldap
auth_provider = ldap
chpass_provider = ldap

ldap_uri = ldaps://gateway:636/
ldap_search_base = dc=testfacility,dc=org

ldap_tls_cacert = /etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem
cache_credentials = True
ldap_tls_reqcert = demand

[sssd]
services = nss, pam, autofs
domains = default

[nss]
homedir_substring = /home
EOF
    echo "✔ sssd.conf written"

    echo "[7/10] Setting permissions for sssd.conf..."
    chmod 600 /etc/sssd/sssd.conf
    echo "✔ Permissions set"

    echo "[8/10] Restarting services..."
    systemctl restart sssd
    systemctl restart oddjobd
    echo "✔ Services restarted"

    echo "[9/10] Enabling services on boot..."
    systemctl enable sssd
    systemctl enable oddjobd
    echo "✔ Services enabled"

    echo "[10/10] Updating hosts file..."
    cat << 'EOF' >> /etc/hosts
192.168.0.54 gateway
EOF
    echo "=============================="
    echo " LDAP Client Setup COMPLETE"
    echo "=============================="
fi

echo "Continuing with rest of script..."

mkdir -p $(dirname /etc/polkit-1/rules.d/disable-network.rules)
cat << 'EOF' > /etc/polkit-1/rules.d/disable-network.rules
polkit.addRule(function(action, subject) {
    if (subject.user == "student" &&
        (action.id == "org.freedesktop.NetworkManager.enable-disable-network" ||
        action.id == "org.freedesktop.NetworkManager.enable-disable-wifi" ||
        action.id == "org.freedesktop.NetworkManager.enable-disable-wwan" ||
        action.id == "org.freedesktop.NetworkManager.network-control" ||
        action.id == "org.freedesktop.NetworkManager.settings.modify.system" ||
        action.id == "org.freedesktop.NetworkManager.settings.modify.global-dns" ||
        action.id == "org.freedesktop.NetworkManager.settings.modify.hostname")) {
        return polkit.Result.NO;
    }
});

EOF

mkdir -p $(dirname /etc/gdm/PostSession/Default)
cat << 'EOF' > /etc/gdm/PostSession/Default
#!/bin/bash
/opt/archive_home.sh "$USER"
#Script to tell server that a user has logged out
python3 /opt/logout.py >> /var/log/logout_log.txt

exit 0

EOF

chmod +x /etc/gdm/PostSession/Default
mkdir -p $(dirname /etc/gdm/PostLogin/Default)
cat << 'EOF' > /etc/gdm/PostLogin/Default
#!/bin/bash
/opt/reset_home.sh "$USER"
#Script to tell server that a user has logged in
python3 /opt/login.py >> /var/log/login_log.txt

exit 0

EOF

chmod +x /etc/gdm/PostLogin/Default

mkdir -p ~/.ssh
echo "192.168.88.249 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts
echo "localghost ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts
echo "local.ghost ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts

sudo groupadd -g 2001 student
sudo chown -R admin:admin /usr/bin/gnome-control-center
sudo chmod 774 /usr/bin/gnome-control-center
sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc
echo -e "[code]\nname=Visual Studio Code\nbaseurl=https://packages.microsoft.com/yumrepos/vscode\nenabled=1\nautorefresh=1\ntype=rpm-md\ngpgcheck=1\ngpgkey=https://packages.microsoft.com/keys/microsoft.asc" | sudo tee /etc/yum.repos.d/vscode.repo > /dev/null
sudo dnf upgrade -y
sudo dnf install -y cmake code firefox gcc gdb git java-21-openjdk-devel make python3 python3-virtualenv valgrind ripgrep neovim helix nano
sudo rm -rf /opt/home_template/.vscode/extensions/
sudo mkdir -p /opt/home_template/.vscode/extensions
code --install-extension ms-python.debugpy --install-extension ms-python.python --install-extension ms-python.vscode-pylance --install-extension ms-toolsai.jupyter --install-extension ms-vscode.cpptools --install-extension redhat.java --install-extension vscjava.vscode-gradle --install-extension vscjava.vscode-java-debug --install-extension vscjava.vscode-java-dependency --install-extension vscjava.vscode-java-pack --install-extension vscjava.vscode-java-test --install-extension vscjava.vscode-maven
sudo mv /home/admin/.vscode/extensions/ /opt/home_template/.vscode
sudo chown -R root:root /opt/home_template/.vscode
sudo chown -R admin:admin /usr/bin/gnome-boxes
sudo chmod 774 /usr/bin/gnome-boxes
sudo chown -R admin:admin /usr/bin/gnome-calculator
sudo chmod 774 /usr/bin/gnome-calculator
sudo chown -R admin:admin /usr/bin/gnome-calendar
sudo chmod 774 /usr/bin/gnome-calendar
sudo chown -R admin:admin /usr/bin/gnome-clocks
sudo chmod 774 /usr/bin/gnome-clocks
sudo chown -R admin:admin /usr/bin/gnome-connections
sudo chmod 774 /usr/bin/gnome-connections
sudo chown -R admin:admin /usr/bin/gnome-contacts
sudo chmod 774 /usr/bin/gnome-contacts
sudo chown -R admin:admin /usr/bin/gnome-disks
sudo chmod 774 /usr/bin/gnome-disks
sudo chown -R admin:admin /usr/bin/gnome-maps
sudo chmod 774 /usr/bin/gnome-maps
sudo chown -R admin:admin /usr/bin/gnome-software
sudo chmod 774 /usr/bin/gnome-software
sudo chown -R admin:admin /usr/bin/gnome-tour
sudo chmod 774 /usr/bin/gnome-tour
sudo chown -R admin:admin /usr/bin/gnome-weather
sudo chmod 774 /usr/bin/gnome-weather
sudo chown -R admin:admin /usr/bin/libreoffice
sudo chmod 774 /usr/bin/libreoffice
sudo chown -R admin:admin /usr/bin/rhythmbox
sudo chmod 774 /usr/bin/rhythmbox

#Use chown for the admin

mkdir -p $(dirname /opt/home_template/.config/Code/User/settings.json)
cat << 'EOF' > /opt/home_template/.config/Code/User/settings.json
{
    "workbench.startupEditor": "none",
    "chat.agent.enabled": false
}

EOF

#Copy over home template to /etc/skel for new accounts to use as default
sudo cp -r /opt/home_template/ /etc/skel/

mkdir -p $(dirname /etc/dconf/db/local.d/00-logout)
cat << 'EOF' > /etc/dconf/db/local.d/00-logout
[org/gnome/desktop/lockdown]
disable-lock-screen=true
disable-user-switching=true

[org/gnome/login-screen]
disable-user-list=true

[org/gnome/settings-daemon/plugins/power]
sleep-inactive-ac-type='nothing'
EOF

mkdir -p $(dirname /etc/dconf/db/local.d/locks/lockdown)
cat << 'EOF' > /etc/dconf/db/local.d/locks/lockdown
/org/gnome/desktop/lockdown/disable-lock-screen
/org/gnome/desktop/lockdown/disable-user-switching
/org/gnome/login-screen/disable-user-list
/org/gnome/settings-daemon/plugins/power/sleep-inactive-ac-type
EOF

mkdir -p $(dirname /etc/sudoers)
cat << 'EOF' > /etc/sudoers
## Sudoers allows particular users to run various commands as
## the root user, without needing the root password.
##
## Examples are provided at the bottom of the file for collections
## of related commands, which can then be delegated out to particular
## users or groups.
## 
## This file must be edited with the 'visudo' command.

## Host Aliases
## Groups of machines. You may prefer to use hostnames (perhaps using 
## wildcards for entire domains) or IP addresses instead.
# Host_Alias     FILESERVERS = fs1, fs2
# Host_Alias     MAILSERVERS = smtp, smtp2

## User Aliases
## These aren't often necessary, as you can use regular groups
## (ie, from files, LDAP, NIS, etc) in this file - just use %groupname 
## rather than USERALIAS
# User_Alias ADMINS = jsmith, mikem


## Command Aliases
## These are groups of related commands...

## Networking
# Cmnd_Alias NETWORKING = /sbin/route, /sbin/ifconfig, /bin/ping, /sbin/dhclient, /usr/bin/net, /sbin/iptables, /usr/bin/rfcomm, /usr/bin/wvdial, /sbin/iwconfig, /sbin/mii-tool

## Installation and management of software
# Cmnd_Alias SOFTWARE = /bin/rpm, /usr/bin/up2date, /usr/bin/yum

## Services
# Cmnd_Alias SERVICES = /sbin/service, /sbin/chkconfig, /usr/bin/systemctl start, /usr/bin/systemctl stop, /usr/bin/systemctl reload, /usr/bin/systemctl restart, /usr/bin/systemctl status, /usr/bin/systemctl enable, /usr/bin/systemctl disable

## Updating the locate database
# Cmnd_Alias LOCATE = /usr/bin/updatedb

## Storage
# Cmnd_Alias STORAGE = /sbin/fdisk, /sbin/sfdisk, /sbin/parted, /sbin/partprobe, /bin/mount, /bin/umount

## Delegating permissions
# Cmnd_Alias DELEGATING = /usr/sbin/visudo, /bin/chown, /bin/chmod, /bin/chgrp 

## Processes
# Cmnd_Alias PROCESSES = /bin/nice, /bin/kill, /usr/bin/kill, /usr/bin/killall

## Drivers
# Cmnd_Alias DRIVERS = /sbin/modprobe

# Defaults specification

#
# Refuse to run if unable to disable echo on the tty.
#
Defaults   !visiblepw

#
# Preserving HOME has security implications since many programs
# use it when searching for configuration files. Note that HOME
# is already set when the the env_reset option is enabled, so
# this option is only effective for configurations where either
# env_reset is disabled or HOME is present in the env_keep list.
#
Defaults    always_set_home
Defaults    match_group_by_gid

# Prior to version 1.8.15, groups listed in sudoers that were not
# found in the system group database were passed to the group
# plugin, if any. Starting with 1.8.15, only groups of the form
# %:group are resolved via the group plugin by default.
# We enable always_query_group_plugin to restore old behavior.
# Disable this option for new behavior.
Defaults    always_query_group_plugin

Defaults    env_reset
Defaults    env_keep =  "COLORS DISPLAY HOSTNAME HISTSIZE KDEDIR LS_COLORS"
Defaults    env_keep += "MAIL QTDIR USERNAME LANG LC_ADDRESS LC_CTYPE"
Defaults    env_keep += "LC_COLLATE LC_IDENTIFICATION LC_MEASUREMENT LC_MESSAGES"
Defaults    env_keep += "LC_MONETARY LC_NAME LC_NUMERIC LC_PAPER LC_TELEPHONE"
Defaults    env_keep += "LC_TIME LC_ALL LANGUAGE LINGUAS _XKB_CHARSET XAUTHORITY"

#
# Adding HOME to env_keep may enable a user to run unrestricted
# commands via sudo.
#
# Defaults   env_keep += "HOME"

Defaults    secure_path = /usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/var/lib/snapd/snap/bin

## Next comes the main part: which users can run what software on 
## which machines (the sudoers file can be shared between multiple
## systems).
## Syntax:
##
## 	user	MACHINE=COMMANDS
##
## The COMMANDS section may have other options added to it.
##
## Allow root to run any commands anywhere 
root	ALL=(ALL) 	ALL

## Allows members of the 'sys' group to run networking, software, 
## service management apps and more.
# %sys ALL = NETWORKING, SOFTWARE, SERVICES, STORAGE, DELEGATING, PROCESSES, LOCATE, DRIVERS

## Allows people in group wheel to run all commands
%wheel	ALL=(ALL)	ALL

## Same thing without a password
%wheel	ALL=(ALL)	NOPASSWD: ALL

## Allows members of the users group to mount and unmount the 
## cdrom as root
# %users  ALL=/sbin/mount /mnt/cdrom, /sbin/umount /mnt/cdrom

## Allows members of the users group to shutdown this system
# %users  localhost=/sbin/shutdown -h now

## Read drop-in files from /etc/sudoers.d (the # here does not mean a comment)
#includedir /etc/sudoers.d

EOF

#Shouldn't need this (Test Facility 2025)
#sudo /opt/reset_home.sh "student"

## Create .ssh file if it doesn't exist
mkdir -p /home/admin/.ssh
chmod 700 /home/admin/.ssh

## Create authorized_keys file and set proper permissions
touch /home/admin/.ssh/authorized_keys
chmod 600 /home/admin/.ssh/authorized_keys
sudo chown -R admin:admin /home/admin/.ssh

## Copy in default ssh keys
echo "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPy4TJ3c6qPde/2Ski8s8jclRobCNTcwL5GHT8IBdlfE goldfrank@SEAS-KYC91XWVH2" >> /home/admin/.ssh/authorized_keys
echo "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIO3aA0RbtvEzEVg9ldZDSN2DZZwcnvlqffrQR+DjkHjP server@fedora" >> /home/admin/.ssh/authorized_keys
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
systemctl restart sshd
dconf update
sudo systemctl restart polkit
sudo systemctl restart gdm
