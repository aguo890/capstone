#!/bin/bash

# Archive the home directory of a user
# Usage: ./archive_home.sh <username>
# Place this script in /opt/, make it executable, and add it to /etc/gdm/PostSession/Default as `/opt/archive_home.sh $USER`

ARCHIVE_DIR="{{ARCHIVE_DIR}}"
DEFAULT_HOME="{{HOME_TEMPLATE}}"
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
