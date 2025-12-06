import ldap
import ldap.modlist as modlist
import os
import base64
import hashlib
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


#generate SSHA password
def generate_ssha(password: str) -> str:
    salt = os.urandom(4)
    sha = hashlib.sha1(password.encode() + salt).digest()
    return "{SSHA}" + base64.b64encode(sha + salt).decode()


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
def create_ldap_user(gwid, first_name, last_name, email, password) -> dict:
    """
    Creates an LDAP user using python-ldap and LDAPS (port 636).
    """

    # DN for the new user
    dn = f"uid={gwid},ou=People,dc=testfacility,dc=org"

    # Convert to SSHA
    ldap_password = generate_ssha(password)

    # The entry to create
    attrs = {
        "objectClass": [b"inetOrgPerson", b"organizationalPerson", b"person", b"top"],
        "uid": [gwid.encode()],
        "cn": [first_name.encode()],
        "sn": [last_name.encode()],
        "mail": [email.encode()],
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
