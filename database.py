# database.py

import mysql.connector
import os
from datetime import datetime

mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password=f"{os.environ['SQL_PASS']}"
)

mycursor = mydb.cursor()

mycursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

mycursor.execute("CREATE DATABASE IF NOT EXISTS testing_facility_database")
mycursor.execute("USE testing_facility_database")

mycursor.execute("DROP TABLE IF EXISTS lab;")
mycursor.execute("""
    CREATE TABLE lab(
        lab_id varchar(50), 
        device_id int, 
        student_email varchar(50), 
        proctor_id int, 
        PRIMARY KEY (lab_id),
        CONSTRAINT fk_lab_device FOREIGN KEY (device_id) REFERENCES device(device_id),
        CONSTRAINT fk_lab_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id)
    );
""")

mycursor.execute("DROP TABLE IF EXISTS proctors;")
mycursor.execute("""
    CREATE TABLE proctors(
        proctor_id int AUTO_INCREMENT,
        password varchar(50) not null,
        first_name varchar(50) not null, 
        last_name varchar(50) not null,  
        lab_id varchar(50),
        email varchar(50) not null, 
        PRIMARY KEY (proctor_id)
    );

""")

mycursor.execute("DROP TABLE IF EXISTS device;")
mycursor.execute(""" 
    CREATE TABLE device( 
        device_id int AUTO_INCREMENT,
        MAC_address varchar(50),
        student_using varchar(50), 
        PRIMARY KEY (device_id)
    );
""")

mycursor.execute("DROP TABLE IF EXISTS session;")
mycursor.execute("""
    CREATE TABLE session(
        session_id int AUTO_INCREMENT,
        lab_id varchar(50), 
        student_email varchar(50), 
        proctor_id int, 
        device_id int,
        date DATETIME, 
        PRIMARY KEY (session_id),
        CONSTRAINT fk_session_lab FOREIGN KEY (lab_id) REFERENCES lab(lab_id),
        CONSTRAINT fk_session_proctor FOREIGN KEY (proctor_id) REFERENCES proctors(proctor_id),
        CONSTRAINT fk_session_device FOREIGN KEY (device_id) REFERENCES device(device_id)
    );
""")

mycursor.execute("DROP TABLE IF EXISTS lab_template;")
mycursor.execute("""
    CREATE TABLE lab_template( 
        quiz_test varchar(50),
        session_id int,
        student_id varchar(50), 
        PRIMARY KEY (session_id),
        CONSTRAINT fk_lab_template_session FOREIGN KEY (session_id) REFERENCES session(session_id)
    );
""")

mycursor.execute("DROP TABLE IF EXISTS files;")
mycursor.execute("""
    CREATE TABLE files(
        file_id INT AUTO_INCREMENT,
        filename VARCHAR(255) NOT NULL,
        file_path VARCHAR(500) NOT NULL,
        file_type VARCHAR(100),
        file_size BIGINT,
        upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (file_id)
    );
""")

mycursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

# SAMPLE DATASET

# Insert proctors including lab_id
proctors = [
    ("pass123", "Alice", "Smith", "LabA", "alice.smith@example.com"),
    ("pass234", "Bob", "Jones", "LabB", "bob.jones@example.com"),
    ("pass345", "Carol", "Taylor", "LabC", "carol.taylor@example.com")
]

for p in proctors:
    mycursor.execute(
        "INSERT INTO proctors (password, first_name, last_name, lab_id, email) VALUES (%s, %s, %s, %s, %s)", p)

# Insert devices
devices = [
    ("00:11:22:33:44:55", "alice.smith@example.com"),
    ("66:77:88:99:AA:BB", "bob.jones@example.com"),
    ("CC:DD:EE:FF:00:11", "carol.taylor@example.com"),
    ("BB:AA:FF:CC:44:22", "aaron.guo@example.com")
]

for device in devices:
    mycursor.execute(
        "INSERT INTO device (MAC_address, student_using) VALUES (%s, %s)", device)

# Insert labs (must align with proctor and device IDs)
labs = [
    ("LabA", 1, "alice.smith@example.com", 1)
    ("LabB", 2, "bob.jones@example.com", 2),
    ("LabC", 3, "carol.taylor@example.com", 3)
]

for lab in labs:
    mycursor.execute(
        "INSERT INTO lab (lab_id, device_id, student_email, proctor_id) VALUES (%s, %s, %s, %s)", lab)

# Insert sessions
sessions = [
    ("LabA", "alice.smith@example.com", 1, 1, datetime.now()),
    ("LabB", "bob.jones@example.com", 2, 2, datetime.now()),
    ("LabC", "carol.taylor@example.com", 3, 3, datetime.now())
]

for i, session in enumerate(sessions, 1):
    mycursor.execute(
        "INSERT INTO session (session_id, lab_id, student_email, proctor_id, device_id, date) VALUES (%s, %s, %s, %s, %s, %s)",
        (i, *session))

# Insert lab templates
lab_templates = [
    ("Quiz1", 1, "alice.smith@example.com"),
    ("Quiz2", 2, "bob.jones@example.com"),
    ("Quiz3", 3, "carol.taylor@example.com")
]

for lab_template in lab_templates:
    mycursor.execute(
        "INSERT INTO lab_template (quiz_test, session_id, student_id) VALUES (%s, %s, %s)", lab_template)

mydb.commit()