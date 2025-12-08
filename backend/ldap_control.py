import ldap
import ldap.modlist as modlist
import os
import subprocess
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


#generate LDAP password
def generate_ldap_password(password: str) -> str:
    result = subprocess.run(
        ["slappasswd", "-s", password],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


#connect to LDAP using LDAPS
def ldap_connect_ldaps():
    
    ldap_url = os.getenv("LDAP_URL", "ldaps://host.docker.internal:636")

    # Enable strict certificate checking only if your certs are valid
    ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_ALLOW)

    # Initialize connection
    conn = ldap.initialize(ldap_url)

    # Force TLS
    conn.set_option(ldap.OPT_X_TLS, ldap.OPT_X_TLS_DEMAND)
    conn.set_option(ldap.OPT_X_TLS_DEMAND, True)

    # Bind
    admin_dn = "cn=manager,dc=testfacility,dc=org"
    admin_pw = os.getenv("LDAP_ADMIN_PASSWORD", "adminpassword")

    logger.info(f"Binding as {admin_dn}")

    conn.simple_bind_s(admin_dn, admin_pw)
    return conn


#create using in LDAP
def create_ldap_user(gwid, posix_uid, first_name, last_name, email, password) -> dict:
    """
    Creates an LDAP user using python-ldap and LDAPS (port 636).
    """

    # DN for the new user
    dn = f"uid={gwid},ou=People,dc=testfacility,dc=org"

    # Convert to SSHA
    ldap_password = generate_ldap_password(password)
    # ldap_password  = "{SSHA}kFEF7UFV7eV+rT74WqQLzIzhSOR4++ol" # Pre-generated for "test123"

    # The entry to create
    attrs = {
        "objectClass": [
            b"inetOrgPerson",
            b"posixAccount",
            b"shadowAccount",
        ],
        "uid": [gwid.encode()],
        "cn": [first_name.encode()],
        "sn": [last_name.encode()],
        "mail": [email.encode()],
        "uidNumber": [str(posix_uid).encode()],
        "gidNumber": [b"2000"],
        "homeDirectory": [f"/home/{gwid}".encode()],
        "loginShell": [b"/bin/bash"],
        "userPassword": [ldap_password.encode()],
    }


    ldif = modlist.addModlist(attrs)

    try:
        conn = ldap_connect_ldaps()
    except ldap.LDAPError as e:
        return {"success": False, "message": f"LDAP connection failed: {e}"}

    try:
        conn.add_s(dn, ldif)
        logger.info(f"Created LDAP user: {dn}")
        return {"success": True, "message": "LDAP user created successfully"}
    except ldap.ALREADY_EXISTS:
        logger.error("LDAP user already exists.")
        return {"success": False, "message": "User already exists in LDAP."}
    except ldap.LDAPError as e:
        logger.error(f"Create failed: {e}")
        return {"success": False, "message": f"LDAP error: {e}"}
    finally:
        conn.unbind_s()

# delete user in LDAP
def delete_ldap_user(gwid) -> dict:
    """
    Deletes an LDAP user by GWID (uid).
    """

    dn = f"uid={gwid},ou=People,dc=testfacility,dc=org"

    try:
        conn = ldap_connect_ldaps()
    except ldap.LDAPError as e:
        return {"success": False, "message": f"LDAP connection failed: {e}"}

    try:
        conn.delete_s(dn)
        logger.info(f"Deleted LDAP user: {dn}")
        return {"success": True, "message": "LDAP user deleted successfully"}
    except ldap.NO_SUCH_OBJECT:
        logger.error("LDAP user not found.")
        return {"success": False, "message": "User not found in LDAP."}
    except ldap.LDAPError as e:
        logger.error(f"Delete failed: {e}")
        return {"success": False, "message": f"LDAP error: {e}"}
    finally:
        conn.unbind_s()

# edit user in LDAP
def update_ldap_user(gwid, first_name=None, last_name=None, email=None, password=None) -> dict:
    """
    Updates an existing LDAP user's attributes.
    Only modifies fields that are provided.
    """

    dn = f"uid={gwid},ou=People,dc=testfacility,dc=org"

    changes = []

    if first_name:
        changes.append((ldap.MOD_REPLACE, "cn", first_name.encode()))

    if last_name:
        changes.append((ldap.MOD_REPLACE, "sn", last_name.encode()))

    if email:
        changes.append((ldap.MOD_REPLACE, "mail", email.encode()))

    if password:
        ldap_password = generate_ldap_password(password)
        changes.append((ldap.MOD_REPLACE, "userPassword", ldap_password.encode()))

    if not changes:
        return {"success": False, "message": "No changes provided"}

    try:
        conn = ldap_connect_ldaps()
    except ldap.LDAPError as e:
        return {"success": False, "message": f"LDAP connection failed: {e}"}

    try:
        conn.modify_s(dn, changes)
        logger.info(f"Updated LDAP user: {dn}")
        return {"success": True, "message": "LDAP user updated successfully"}
    except ldap.NO_SUCH_OBJECT:
        logger.error("LDAP user not found.")
        return {"success": False, "message": "User not found in LDAP."}
    except ldap.LDAPError as e:
        logger.error(f"Update failed: {e}")
        return {"success": False, "message": f"LDAP error: {e}"}
    finally:
        conn.unbind_s()


