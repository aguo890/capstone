#!/bin/sh

set -e  # Exit immediately if any command fails
set -u  # Treat unset variables as errors
set -o pipefail  # Fail if any part of a pipeline fails

echo "=============================="
echo " Starting LDAP Client Setup"
echo "=============================="

echo "[1/8] Installing required packages..."
dnf -y install openldap-clients sssd sssd-ldap oddjob-mkhomedir
echo "✔ Packages installed"

echo "[2/8] Switching authentication provider to SSSD..."
authselect select sssd with-mkhomedir --force
echo "✔ Authentication provider switched"

echo "[3/8] Installing CA certificate..."
mv ldap-cert.crt /etc/pki/ca-trust/source/anchors/
echo "✔ Certificate moved"

echo "[4/8] Updating system CA trust..."
update-ca-trust extract
echo "✔ CA trust updated"

echo "[5/8] Writing SSSD configuration..."
cat << 'EOF' > /etc/sssd/sssd.conf
[domain/default]
id_provider = ldap
autofs_provider = ldap
auth_provider = ldap
chpass_provider = ldap

ldap_uri = ldaps://192.168.0.54:636/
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

echo "[6/8] Setting permissions for sssd.conf..."
chmod 600 /etc/sssd/sssd.conf
echo "✔ Permissions set"

echo "[7/8] Restarting services..."
systemctl restart sssd
systemctl restart oddjobd
echo "✔ Services restarted"

echo "[8/8] Enabling services on boot..."
systemctl enable sssd
systemctl enable oddjobd
echo "✔ Services enabled"

echo "=============================="
echo " LDAP Client Setup COMPLETE"
echo "=============================="

