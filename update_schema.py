import sqlite3
from datetime import datetime

conn = sqlite3.connect('event_engagement.db')
cursor = conn.cursor()

# Add missing columns if they don't exist
try:
    cursor.execute('ALTER TABLE registrations ADD COLUMN subject_registered_time TIMESTAMP')
    print("Added subject_registered_time to registrations")
except sqlite3.OperationalError as e:
    print(f"Column already exists in registrations: {e}")

try:
    cursor.execute('ALTER TABLE event_activity ADD COLUMN subject_action_time TIMESTAMP')
    print("Added subject_action_time to event_activity")
except sqlite3.OperationalError as e:
    print(f"Column already exists in event_activity: {e}")

# Update existing records with current timestamp where null
current_time = datetime.now().isoformat()

cursor.execute('UPDATE registrations SET subject_registered_time = registered_at WHERE subject_registered_time IS NULL')
updated_regs = cursor.rowcount
print(f"Updated {updated_regs} registration records with subject_registered_time")

cursor.execute('UPDATE participants SET subject_joined_time = joined_at WHERE subject_joined_time IS NULL AND joined_at IS NOT NULL')
updated_parts_join = cursor.rowcount
print(f"Updated {updated_parts_join} participant records with subject_joined_time")

cursor.execute('UPDATE participants SET subject_left_time = left_at WHERE subject_left_time IS NULL AND left_at IS NOT NULL')
updated_parts_left = cursor.rowcount
print(f"Updated {updated_parts_left} participant records with subject_left_time")

cursor.execute('UPDATE event_activity SET subject_action_time = timestamp WHERE subject_action_time IS NULL')
updated_activity = cursor.rowcount
print(f"Updated {updated_activity} activity records with subject_action_time")

conn.commit()

# Verify the updates
print("\n=== VERIFICATION ===")
cursor.execute("SELECT name, email, subject, registered_at, subject_registered_time FROM registrations LIMIT 3")
for row in cursor.fetchall():
    print(f"Registration: {row[0]} - Subject registered: {row[4]}")

cursor.execute("SELECT name, email, subject, status, subject_joined_time, subject_left_time FROM participants LIMIT 3")
for row in cursor.fetchall():
    print(f"Participant: {row[0]} - Joined: {row[4]}, Left: {row[5]}")

conn.close()
print("\nDatabase schema updated successfully!")