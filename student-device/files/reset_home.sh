#!/bin/bash

# Reset the home directory of a user
# Usage: ./reset_home.sh <username>
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostLogin/Default as `/opt/reset_home.sh $USER`

DEFAULT_HOME="{{HOME_TEMPLATE}}"
USER="$1"
USER_HOME="/home/$USER"

if [ "$USER" != "admin" ]; then
    # Reset the home directory
    rm -rf "$USER_HOME"
    mkdir -p "$USER_HOME"
    rsync -a "$DEFAULT_HOME/" "$USER_HOME/"
    chown -R $USER:$USER "$USER_HOME"
fi
