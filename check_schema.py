import sqlite3

conn = sqlite3.connect('event_engagement.db')
cursor = conn.cursor()

print("=== REGISTRATIONS TABLE SCHEMA ===")
cursor.execute("PRAGMA table_info(registrations)")
for row in cursor.fetchall():
    print(f"Column: {row[1]}, Type: {row[2]}")

print("\n=== PARTICIPANTS TABLE SCHEMA ===")
cursor.execute("PRAGMA table_info(participants)")
for row in cursor.fetchall():
    print(f"Column: {row[1]}, Type: {row[2]}")

print("\n=== EVENT_ACTIVITY TABLE SCHEMA ===")
cursor.execute("PRAGMA table_info(event_activity)")
for row in cursor.fetchall():
    print(f"Column: {row[1]}, Type: {row[2]}")

print("\n=== SAMPLE DATA ===")
print("Registration with timing:")
cursor.execute("SELECT name, email, subject, registered_at, subject_registered_time FROM registrations LIMIT 1")
reg = cursor.fetchone()
if reg:
    print(f"Name: {reg[0]}, Email: {reg[1]}, Subject: {reg[2]}")
    print(f"Registered: {reg[3]}, Subject Registered: {reg[4]}")

print("\nParticipant with timing:")
cursor.execute("SELECT name, email, subject, status, subject_joined_time, subject_left_time FROM participants LIMIT 1")
part = cursor.fetchone()
if part:
    print(f"Name: {part[0]}, Email: {part[1]}, Subject: {part[2]}, Status: {part[3]}")
    print(f"Subject Joined: {part[4]}, Subject Left: {part[5]}")

conn.close()