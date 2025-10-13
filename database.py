import mysql.connector
import os
from datetime import datetime

mydb = mysql.connector.connect(
  host="localhost",
  user="root",
  password=f"{os.environ['SQL_PASS']}"
)

mycursor = mydb.cursor()

mycursor.execute("CREATE DATABASE IF NOT EXISTS testing_facility_database")
mycursor.execute("USE testing_facility_database")

mycursor.execute("""
DROP TABLE IF EXISTS proctors;
CREATE TABLE proctors(
    id int(1) not null,
    password varchar(50) not null,
    first_name varchar(50) not null, 
    last_name varchar(50) not null,  
    lab_section varchar(50),
    email varchar(50) not null, 
    PRIMARY KEY (id)
);
""")

mycursor.execute("""
DROP TABLE IF EXISTS lab;
CREATE TABLE lab(
    device_id int(1), 
    student_email varchar(50), 
    proctor_id int(1), 
    lab_section varchar(50), 
    PRIMARY KEY (lab_section)
);
""")

mycursor.execute("""
DROP TABLE IF EXISTS session;
CREATE TABLE session(
    session_num int(1),
    lab_section varchar(50), 
    student_email varchar(50), 
    proctor_id int(1), 
    device_id int(1),
    date varchar(50), 
    PRIMARY KEY (session_num)
);
""")

mycursor.execute("""
DROP TABLE IF EXISTS device;
CREATE TABLE device( 
    device_id int(1),
    MAC_address varchar(50),
    student_using varchar(50), 
    PRIMARY KEY (device_id)
);
""")

mycursor.execute("""
DROP TABLE IF EXISTS lab_template;
CREATE TABLE lab_template( 
    quiz_test varchar(50),
    session_id int(1),
    student_id varchar(50), 
    PRIMARY KEY (session_id)
);
""")