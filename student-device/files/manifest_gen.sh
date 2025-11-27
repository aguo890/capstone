#!/bin/bash

# Output file
MANIFEST_FILE="manifest.json"

# Get unique hardware identifier (DMI serial number)
# TODO: this is hardware specific; may need to be adjusted
HW_UUID=$(dmidecode -s system-serial-number)
IP_ADDR=$(ip -br a | grep -o "192\.168\.88\.[0-9]\+")

# Write header to manifest file
echo "{" > "$MANIFEST_FILE"
echo "  \"UUID\": \"$HW_UUID\"," >> "$MANIFEST_FILE"
echo "  \"IP\" : \"$IP_ADDR\"," >> "$MANIFEST_FILE"
echo "  \"MAC\": {" >> "$MANIFEST_FILE"

# Loop through all network interfaces and get their MAC addresses
interfaces=($(ls /sys/class/net/))
total=${#interfaces[@]}
count=0

for iface in "${interfaces[@]}"; do
    MAC=$(cat /sys/class/net/"$iface"/address)
    count=$((count + 1))
    if [ "$count" -lt "$total" ]; then
        echo -e "    \"$iface\": \"$MAC\"," >> "$MANIFEST_FILE"
    else
        echo -e "    \"$iface\": \"$MAC\"" >> "$MANIFEST_FILE"
    fi
done

echo "  }" >> "$MANIFEST_FILE"
echo "}" >> "$MANIFEST_FILE"

#`chmod +x manifest_gen.sh`
#`./manifest_gen.sh`
#`cat manifest.json`
#
#

mkdir -p ~/.ssh
echo "192.168.88.249 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts
echo "localghost ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts
echo "local.ghost ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFq+yNbDX9+shGaqy3GkN9xsJm46lsPzRvVLJl2od4rs" >> ~/.ssh/known_hosts

echo "-----BEGIN OPENSSH PRIVATE KEY-----
KEY CONTENTS HERE
-----END OPENSSH PRIVATE KEY-----" > priv

chmod 600 priv

scp -i priv $MANIFEST_FILE manifests@local.ghost:~/manifest_${HW_UUID}.json

rm priv
