#!/bin/bash
USERNAME=${whoami}
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="/tmp/${USERNAME}_${TIMESTAMP}.log"
SESSION_MARKER="/tmp/${USERNAME}_session_marker"

if [ "$USER" == "{{STUDENT_USER}}" ]; then
    # Function to prompt for student information
    prompt_student_info() {
        while true; do
            GWID=$(zenity --entry --title="GWID" --text="Enter your GWID (G12345678):" --width=400)
            if [[ $? -eq 0 && $GWID =~ ^G[0-9]{8}$ ]]; then
                break
            else
                zenity --error --title="Invalid GWID" --text="Invalid GWID. Please enter a GWID starting with G followed by 8 digits." --width=400
            fi
        done

        while true; do
            NAME=$(zenity --entry --title="Name" --text="Enter your full name:" --width=400)
            if [[ $? -eq 0 && $NAME =~ ^[^\ ]+\ [^\ ]+$ ]]; then
                break
            else
                zenity --error --title="Invalid Name" --text="Invalid name. Please enter your full name." --width=400
            fi
        done

        zenity --info --title="Academic Integrity Agreement" --text="By continuing, you agree to abide by GW's academic integrity policies and confirm your identity for this monitored assessment." --width=400

        # Log the student info after they provide it
        echo "GWID: $GWID" > "$LOG_FILE"
        echo "Name: $NAME" >> "$LOG_FILE"
        echo "Timestamp: $TIMESTAMP" >> "$LOG_FILE"

        # Mark the session as verified
        echo "verified" > "$SESSION_MARKER"
    }

    # Ensure the session marker file exists
    if [[ ! -f "$SESSION_MARKER" ]]; then
        touch "$SESSION_MARKER"
    fi

    # Check if the session marker is empty; if so, prompt for information
    if [[ ! -s "$SESSION_MARKER" ]]; then
        prompt_student_info
    fi

    # # Set up a cron job to verify the session marker regularly
    # CRON_JOB="* * * * * root [ -s \"$SESSION_MARKER\" ] || bash -c 'DISPLAY=:0 /opt/verify_user.sh'"
    # CRON_FILE="/etc/cron.d/verify_user"

    # if [[ ! -f "$CRON_FILE" ]]; then
    #     echo "$CRON_JOB" > "$CRON_FILE"
    #     chmod 644 "$CRON_FILE"
    #     chown root:root "$CRON_FILE"
    # fi
fi

exit 0
