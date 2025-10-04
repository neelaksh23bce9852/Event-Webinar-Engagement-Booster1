from flask import Flask, request, jsonify, render_template_string, send_file
import sqlite3
import csv
import io
import os
from datetime import datetime

app = Flask(__name__)

# Available subjects - participants can only attend their registered subject
SUBJECTS = [
    'Technology & AI', 'Business & Entrepreneurship', 'Design & Creativity',
    'Marketing & Sales', 'Health & Wellness', 'Education & Learning',
    'Finance & Investment', 'Science & Research'
]

# Event sessions by subject - control which subjects are active
EVENT_SESSIONS = {subject: {'active': True} for subject in SUBJECTS}

def init_db():
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS registrations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL, subject TEXT NOT NULL,
        registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        subject_registered_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS participants (
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL,
        name TEXT NOT NULL, subject TEXT NOT NULL, status TEXT NOT NULL,
        joined_at TIMESTAMP, left_at TIMESTAMP,
        subject_joined_time TIMESTAMP, subject_left_time TIMESTAMP)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS event_activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL,
        name TEXT NOT NULL, action TEXT NOT NULL, subject TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        subject_action_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS email_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, to_email TEXT NOT NULL,
        subject TEXT NOT NULL, body TEXT NOT NULL,
        sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, status TEXT DEFAULT 'sent')''')
    
    # Add new columns to existing tables if they don't exist
    try:
        cursor.execute('ALTER TABLE registrations ADD COLUMN subject_registered_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    try:
        cursor.execute('ALTER TABLE participants ADD COLUMN subject_joined_time TIMESTAMP')
        cursor.execute('ALTER TABLE participants ADD COLUMN subject_left_time TIMESTAMP')
    except sqlite3.OperationalError:
        pass  # Columns already exist
    
    try:
        cursor.execute('ALTER TABLE event_activity ADD COLUMN subject_action_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    conn.commit()
    conn.close()

init_db()

@app.route('/register', methods=['POST'])
def register():
    data = request.json or {}
    if not all(k in data for k in ['email', 'name', 'subject']):
        return jsonify({'error': 'email, name, and subject required'}), 400
    if data['subject'] not in SUBJECTS:
        return jsonify({'error': 'Invalid subject selected'}), 400
    
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    try:
        current_time = datetime.now().isoformat()
        cursor.execute('INSERT INTO registrations (name, email, subject, registered_at, subject_registered_time) VALUES (?, ?, ?, ?, ?)',
                      (data['name'], data['email'], data['subject'], current_time, current_time))
        conn.commit()
        
        # Send registration confirmation email
        send_email(data['email'], f'Registration Confirmed for {data["subject"]}', 
                   f'Hi {data["name"]}, you have successfully registered for the {data["subject"]} event on {current_time}!')
        
        return jsonify({'status': 'registered', 'data': data, 'subject_registered_time': current_time}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already registered'}), 400
    finally:
        conn.close()

@app.route('/participant/join', methods=['POST'])
def participant_join():
    data = request.json or {}
    if 'email' not in data:
        return jsonify({'error': 'email required'}), 400
    
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    
    # Get participant's registered subject and registration time
    cursor.execute('SELECT name, subject, subject_registered_time FROM registrations WHERE email = ?', (data['email'],))
    registration = cursor.fetchone()
    if not registration:
        conn.close()
        return jsonify({'error': 'Participant not registered. Please register first.'}), 400
    
    participant_name, registered_subject, subject_registered_time = registration
    
    # Check if subject event is active
    if not EVENT_SESSIONS[registered_subject]['active']:
        conn.close()
        return jsonify({'error': f'{registered_subject} event is not active'}), 400
    
    current_time = datetime.now().isoformat()
    
    # Update or insert participant
    cursor.execute('SELECT * FROM participants WHERE email = ?', (data['email'],))
    if cursor.fetchone():
        cursor.execute('UPDATE participants SET status = ?, joined_at = ?, subject_joined_time = ? WHERE email = ?',
                      ('joined', current_time, current_time, data['email']))
    else:
        cursor.execute('INSERT INTO participants (email, name, subject, status, joined_at, subject_joined_time) VALUES (?, ?, ?, ?, ?, ?)',
                      (data['email'], participant_name, registered_subject, 'joined', current_time, current_time))
    
    # Log activity with subject timing
    cursor.execute('INSERT INTO event_activity (email, name, action, subject, timestamp, subject_action_time) VALUES (?, ?, ?, ?, ?, ?)',
                  (data['email'], participant_name, 'joined', registered_subject, current_time, current_time))
    conn.commit()
    conn.close()
    
    send_email(data['email'], f'Welcome to {registered_subject}!', 
               f'Hi {participant_name}, you joined the {registered_subject} event at {current_time}! You registered for this subject on {subject_registered_time}.')
    
    return jsonify({
        'status': 'participant joined', 
        'subject': registered_subject,
        'subject_registered_time': subject_registered_time,
        'subject_joined_time': current_time
    }), 200

@app.route('/participant/leave', methods=['POST'])
def participant_leave():
    data = request.json or {}
    if 'email' not in data:
        return jsonify({'error': 'email required'}), 400
    
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    
    # Get participant info including subject timing
    cursor.execute('SELECT name, subject, subject_joined_time FROM participants WHERE email = ?', (data['email'],))
    participant = cursor.fetchone()
    
    if participant:
        current_time = datetime.now().isoformat()
        participant_name, subject, subject_joined_time = participant
        
        cursor.execute('UPDATE participants SET status = ?, left_at = ?, subject_left_time = ? WHERE email = ?',
                      ('left', current_time, current_time, data['email']))
        cursor.execute('INSERT INTO event_activity (email, name, action, subject, timestamp, subject_action_time) VALUES (?, ?, ?, ?, ?, ?)',
                      (data['email'], participant_name, 'left', subject, current_time, current_time))
        conn.commit()
        
        # Calculate duration in the subject event
        if subject_joined_time:
            try:
                joined_dt = datetime.fromisoformat(subject_joined_time)
                left_dt = datetime.fromisoformat(current_time)
                duration = left_dt - joined_dt
                duration_minutes = int(duration.total_seconds() / 60)
                duration_text = f' You participated for {duration_minutes} minutes.'
            except:
                duration_text = ''
        else:
            duration_text = ''
        
        send_email(data['email'], 'Thank you for attending!', 
                   f'Hi {participant_name}, thanks for joining the {subject} event! You left at {current_time}.{duration_text}')
        
        conn.close()
        return jsonify({
            'status': 'participant left', 
            'email': data['email'],
            'subject': subject,
            'subject_left_time': current_time,
            'subject_joined_time': subject_joined_time
        }), 200
    
    conn.close()
    return jsonify({'status': 'participant left', 'email': data['email']}), 200

def send_email(to_email, subject, body):
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    # Default values
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    SENDER_EMAIL = "your-email@gmail.com"
    SENDER_PASSWORD = "your-app-password"
    use_real_email = False
    
    # Try to load email configuration
    try:
        from email_config import SMTP_SERVER, SMTP_PORT, SENDER_EMAIL, SENDER_PASSWORD
        # Check if credentials are configured
        if SENDER_EMAIL != "your-email@gmail.com" and SENDER_PASSWORD != "your-app-password":
            use_real_email = True
        else:
            print("⚠️  Email credentials not configured. Using simulation mode.")
    except ImportError:
        print("⚠️  Email config file not found. Using simulation mode.")
    
    # Log email to database
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    
    if use_real_email:
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = SENDER_EMAIL
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body to email
            msg.attach(MIMEText(body, 'plain'))
            
            # Create SMTP session
            server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
            server.starttls()  # Enable security
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            
            # Send email
            text = msg.as_string()
            server.sendmail(SENDER_EMAIL, to_email, text)
            server.quit()
            
            print(f"📧 EMAIL SUCCESSFULLY SENT to {to_email}")
            print(f"   Subject: {subject}")
            print(f"   From: {SENDER_EMAIL}")
            print(f"   Status: Delivered via SMTP")
            print("-" * 50)
            
            # Log as successfully sent
            cursor.execute('INSERT INTO email_logs (to_email, subject, body, status) VALUES (?, ?, ?, ?)',
                          (to_email, subject, body, 'sent'))
            
        except Exception as e:
            print(f"❌ FAILED to send real email to {to_email}: {str(e)}")
            print(f"   Error details: {type(e).__name__}")
            print("-" * 50)
            
            # Log as failed
            cursor.execute('INSERT INTO email_logs (to_email, subject, body, status) VALUES (?, ?, ?, ?)',
                          (to_email, subject, body, 'failed - ' + str(e)))
    else:
        # Simulation mode - detailed email preview
        print(f"📧 EMAIL SIMULATION to {to_email}")
        print(f"   Subject: {subject}")
        print(f"   Body: {body}")
        print("   Status: Simulated (configure email_config.py for real emails)")
        print("-" * 50)
        
        # Log as simulated
        cursor.execute('INSERT INTO email_logs (to_email, subject, body, status) VALUES (?, ?, ?, ?)',
                      (to_email, subject, body, 'simulated'))
    
    conn.commit()
    conn.close()

@app.route('/subjects', methods=['GET'])
def get_subjects():
    return jsonify([{'name': s, 'active': EVENT_SESSIONS[s]['active']} for s in SUBJECTS])

@app.route('/subject/<subject_name>/toggle', methods=['POST'])
def toggle_subject_session(subject_name):
    if subject_name not in SUBJECTS:
        return jsonify({'error': 'Invalid subject'}), 400
    EVENT_SESSIONS[subject_name]['active'] = not EVENT_SESSIONS[subject_name]['active']
    status = 'activated' if EVENT_SESSIONS[subject_name]['active'] else 'deactivated'
    return jsonify({'subject': subject_name, 'status': status, 'active': EVENT_SESSIONS[subject_name]['active']})

@app.route('/registrations', methods=['GET'])
def list_regs():
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    cursor.execute('SELECT name, email, subject, registered_at, subject_registered_time FROM registrations ORDER BY registered_at DESC')
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{
        'name': r[0], 
        'email': r[1], 
        'subject': r[2], 
        'registered_at': r[3],
        'subject_registered_time': r[4] or r[3]  # Fallback to registered_at if null
    } for r in rows])

@app.route('/stats', methods=['GET'])
def get_stats():
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT name, email, subject, registered_at, subject_registered_time FROM registrations')
    registrations = [{
        'name': r[0], 'email': r[1], 'subject': r[2], 'registered_at': r[3],
        'subject_registered_time': r[4] or r[3]
    } for r in cursor.fetchall()]
    
    cursor.execute('SELECT email, name, subject, status, joined_at, left_at, subject_joined_time, subject_left_time FROM participants')
    participants = [{
        'email': r[0], 'name': r[1], 'subject': r[2], 'status': r[3], 
        'joined_at': r[4], 'left_at': r[5],
        'subject_joined_time': r[6], 'subject_left_time': r[7]
    } for r in cursor.fetchall()]
    
    conn.close()
    
    joined_participants = [p for p in participants if p['status'] == 'joined']
    left_participants = [p for p in participants if p['status'] == 'left']
    joined_emails = {p['email'] for p in joined_participants}
    no_shows = [reg for reg in registrations if reg['email'] not in joined_emails]
    
    # Subject statistics with timing information
    subject_stats = {}
    for subject in SUBJECTS:
        subject_registered = [r for r in registrations if r['subject'] == subject]
        subject_joined = [p for p in joined_participants if p['subject'] == subject]
        subject_left = [p for p in left_participants if p['subject'] == subject]
        

        
        subject_stats[subject] = {
            'registered': len(subject_registered),
            'joined': len(subject_joined),
            'left': len(subject_left),
            'attendance_rate': round((len(subject_joined) / len(subject_registered) * 100) if subject_registered else 0, 2)
        }
    
    return jsonify({
        'total_registered': len(registrations),
        'currently_attending': len(joined_participants),
        'total_left': len(left_participants),
        'no_shows': len(no_shows),
        'attendance_rate': round((len(joined_emails) / len(registrations) * 100) if registrations else 0, 2),
        'registered_participants': registrations,
        'joined_participants': joined_participants,
        'left_participants': left_participants,
        'no_show_participants': no_shows,
        'subject_statistics': subject_stats
    })

@app.route('/event/activity', methods=['GET'])
def event_activity():
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    cursor.execute('SELECT email, name, action, subject, timestamp, subject_action_time FROM event_activity ORDER BY timestamp DESC')
    rows = cursor.fetchall()
    conn.close()
    activity_log = [{
        'email': r[0], 'name': r[1], 'action': r[2], 'subject': r[3], 
        'timestamp': r[4], 'subject_action_time': r[5] or r[4]
    } for r in rows]
    return jsonify({'activity_log': activity_log, 'total_activities': len(activity_log)})

@app.route('/emails', methods=['GET'])
def list_emails():
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    cursor.execute('SELECT to_email, subject, body, sent_at, status FROM email_logs ORDER BY sent_at DESC')
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{'to': r[0], 'subject': r[1], 'body': r[2], 'sent_at': r[3], 'status': r[4]} for r in rows])

@app.route('/download/database', methods=['GET'])
def download_database():
    try:
        return send_file('event_engagement.db', as_attachment=True, download_name='event_engagement_backup.db')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/csv/<table_name>', methods=['GET'])
def download_csv(table_name):
    valid_tables = ['registrations', 'participants', 'event_activity', 'email_logs']
    if table_name not in valid_tables:
        return jsonify({'error': 'Invalid table name'}), 400
    
    conn = sqlite3.connect('event_engagement.db')
    cursor = conn.cursor()
    try:
        cursor.execute(f'SELECT * FROM {table_name}')
        rows = cursor.fetchall()
        cursor.execute(f'PRAGMA table_info({table_name})')
        columns = [row[1] for row in cursor.fetchall()]
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(columns)
        writer.writerows(rows)
        csv_data = output.getvalue()
        output.close()
        
        return send_file(
            io.BytesIO(csv_data.encode('utf-8')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'{table_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/dashboard')
def dashboard():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Subject-Based Event Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; background: #f8f9fa; margin: 0; }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
            .card { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 15px; }
            .form-group label { display: block; margin-bottom: 5px; font-weight: bold; }
            .form-group input, select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; }
            .btn { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; margin: 5px; }
            .btn:hover { background: #0056b3; }
            .btn-success { background: #28a745; }
            .btn-secondary { background: #6c757d; }
            .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin-bottom: 20px; }
            .stat { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }
            .stat-number { font-size: 2em; font-weight: bold; }
            .alert { padding: 15px; margin: 10px 0; border-radius: 4px; }
            .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
            .alert-danger { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🎯 Subject-Based Event Dashboard</h1>
            <p>Participants can only attend events for their registered subject</p>
        </div>
        
        <div class="container">
            <div id="alerts"></div>
            
            <div class="stats" id="stats"></div>
            
            <div class="card" style="margin-bottom: 20px;">
                <h3>📥 Download Data</h3>
                <a href="/download/database" class="btn">Database</a>
                <a href="/download/csv/registrations" class="btn btn-secondary">Registrations CSV</a>
                <a href="/download/csv/participants" class="btn btn-secondary">Participants CSV</a>
                <a href="/download/csv/email_logs" class="btn btn-secondary">Email Logs CSV</a>
            </div>
            
            <div class="grid">
                <div class="card">
                    <h3>📝 Register Participant</h3>
                    <form id="regForm">
                        <div class="form-group">
                            <label>Name:</label>
                            <input type="text" name="name" required>
                        </div>
                        <div class="form-group">
                            <label>Email:</label>
                            <input type="email" name="email" required>
                        </div>
                        <div class="form-group">
                            <label>Subject:</label>
                            <select name="subject" id="subjects" required>
                                <option value="">Select Subject</option>
                            </select>
                        </div>
                        <button type="submit" class="btn">Register</button>
                    </form>
                </div>
                
                <div class="card">
                    <h3>🚪 Track Attendance</h3>
                    <form id="attendForm">
                        <div class="form-group">
                            <label>Participant:</label>
                            <select name="email" id="participants" required>
                                <option value="">Select Participant</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Subject:</label>
                            <input type="text" id="partSubject" readonly style="background: #f8f9fa;">
                        </div>
                        <div class="form-group">
                            <label>Action:</label>
                            <select name="action" required>
                                <option value="">Select Action</option>
                                <option value="join">Join Event</option>
                                <option value="leave">Leave Event</option>
                            </select>
                        </div>
                        <button type="submit" class="btn btn-success">Update</button>
                    </form>
                </div>
                
                <div class="card">
                    <h3>📚 Subject Controls</h3>
                    <div id="subjectControls"></div>
                </div>
                
                <div class="card">
                    <h3>📊 Subject Statistics</h3>
                    <div id="subjectStats"></div>
                </div>
                
                <div class="card">
                    <h3>📧 Email Notifications</h3>
                    <div id="participationTiming"></div>
                </div>
            </div>
        </div>
        
        <script>
            setInterval(loadData, 5000);
            document.addEventListener('DOMContentLoaded', loadData);
            
            document.getElementById('regForm').addEventListener('submit', async (e) => {
                e.preventDefault();
                const data = Object.fromEntries(new FormData(e.target));
                
                try {
                    const response = await fetch('/register', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(data)
                    });
                    const result = await response.json();
                    
                    if (response.ok) {
                        showAlert('Registered successfully!', 'success');
                        e.target.reset();
                        loadData();
                    } else {
                        showAlert(result.error, 'danger');
                    }
                } catch (error) {
                    showAlert('Network error', 'danger');
                }
            });
            
            document.getElementById('attendForm').addEventListener('submit', async (e) => {
                e.preventDefault();
                const formData = new FormData(e.target);
                const email = formData.get('email');
                const action = formData.get('action');
                
                const endpoint = action === 'join' ? '/participant/join' : '/participant/leave';
                
                try {
                    const response = await fetch(endpoint, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ email })
                    });
                    const result = await response.json();
                    
                    if (response.ok) {
                        showAlert(`${action} successful!`, 'success');
                        e.target.reset();
                        document.getElementById('partSubject').value = '';
                        loadData();
                    } else {
                        showAlert(result.error, 'danger');
                    }
                } catch (error) {
                    showAlert('Network error', 'danger');
                }
            });
            
            document.getElementById('participants').addEventListener('change', function() {
                const option = this.options[this.selectedIndex];
                document.getElementById('partSubject').value = option.getAttribute('data-subject') || '';
            });
            
            async function loadData() {
                const timestamp = Date.now(); // Cache busting
                try {
                    const [subjectsRes, statsRes, regsRes, emailsRes] = await Promise.all([
                        fetch(`/subjects?_t=${timestamp}`),
                        fetch(`/stats?_t=${timestamp}`),
                        fetch(`/registrations?_t=${timestamp}`),
                        fetch(`/emails?_t=${timestamp}`)
                    ]);
                    
                    const subjects = await subjectsRes.json();
                    const stats = await statsRes.json();
                    const registrations = await regsRes.json();
                    const emails = await emailsRes.json();
                    
                    updateSubjects(subjects);
                    updateStats(stats);
                    updateParticipants(registrations);
                    updateSubjectControls(subjects);
                    updateSubjectStats(stats.subject_statistics);
                    updateEmailLogs(emails);
                    
                } catch (error) {
                    console.error('Error loading data:', error);
                }
            }
            
            function updateSubjects(subjects) {
                const select = document.getElementById('subjects');
                select.innerHTML = '<option value="">Select Subject</option>';
                subjects.forEach(s => {
                    select.innerHTML += `<option value="${s.name}">${s.name}</option>`;
                });
            }
            
            function updateStats(stats) {
                document.getElementById('stats').innerHTML = `
                    <div class="stat"><div class="stat-number">${stats.total_registered}</div><div>Registered</div></div>
                    <div class="stat"><div class="stat-number">${stats.currently_attending}</div><div>Attending</div></div>
                    <div class="stat"><div class="stat-number">${stats.total_left}</div><div>Left</div></div>
                    <div class="stat"><div class="stat-number">${stats.no_shows}</div><div>No Shows</div></div>
                    <div class="stat"><div class="stat-number">${stats.attendance_rate}%</div><div>Rate</div></div>
                `;
            }
            
            function updateParticipants(registrations) {
                const select = document.getElementById('participants');
                select.innerHTML = '<option value="">Select Participant</option>';
                registrations.forEach(r => {
                    select.innerHTML += `<option value="${r.email}" data-subject="${r.subject}">${r.name} (${r.subject})</option>`;
                });
            }
            
            function updateSubjectControls(subjects) {
                const container = document.getElementById('subjectControls');
                let html = '';
                subjects.forEach(s => {
                    const btnClass = s.active ? 'btn-success' : 'btn-secondary';
                    const status = s.active ? 'Active' : 'Inactive';
                    html += `
                        <div style="display: flex; justify-content: space-between; padding: 10px; margin: 5px 0; background: #f8f9fa; border-radius: 5px;">
                            <span>${s.name}</span>
                            <button onclick="toggleSubject('${s.name}')" class="btn ${btnClass}">${status}</button>
                        </div>
                    `;
                });
                container.innerHTML = html;
            }
            
            function updateSubjectStats(stats) {
                const container = document.getElementById('subjectStats');
                let html = '';
                Object.entries(stats).forEach(([subject, data]) => {
                    const color = data.attendance_rate >= 70 ? '#28a745' : data.attendance_rate >= 50 ? '#ffc107' : '#dc3545';
                    html += `
                        <div style="border: 1px solid #ddd; padding: 10px; margin: 5px 0; border-radius: 5px;">
                            <div style="display: flex; justify-content: space-between;">
                                <strong>${subject}</strong>
                                <span style="color: ${color}; font-weight: bold;">${data.attendance_rate}%</span>
                            </div>
                            <div>Registered: ${data.registered} | Attending: ${data.joined} | Left: ${data.left}</div>
                        </div>
                    `;
                });
                container.innerHTML = html;

            }
            
            function updateEmailLogs(emails) {
                const container = document.getElementById('participationTiming');
                
                if (emails.length === 0) {
                    container.innerHTML = `
                        <div style="text-align: center; color: #666; font-style: italic;">
                            📧 No emails sent yet.<br>
                            Register or join/leave events to see email notifications.
                        </div>
                    `;
                    return;
                }
                
                let html = '<div style="font-size: 0.9em; margin-bottom: 10px;"><strong>Recent Email Notifications:</strong></div>';
                
                // Show last 5 emails
                emails.slice(0, 5).forEach(email => {
                    const statusColor = email.status.includes('sent') || email.status.includes('simulated') ? '#28a745' : '#dc3545';
                    const statusIcon = email.status.includes('sent') || email.status.includes('simulated') ? '✅' : '❌';
                    
                    html += `
                        <div style="border: 1px solid #ddd; padding: 8px; margin: 5px 0; border-radius: 5px; background: #f8f9fa;">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <strong>${email.to}</strong><br>
                                    <small style="color: #666;">${email.subject}</small>
                                </div>
                                <div style="text-align: right;">
                                    <span style="color: ${statusColor}; font-size: 12px;">${statusIcon} ${email.status}</span><br>
                                    <small style="color: #666;">${new Date(email.sent_at).toLocaleString()}</small>
                                </div>
                            </div>
                        </div>
                    `;
                });
                
                if (emails.length > 5) {
                    html += `<div style="text-align: center; margin-top: 10px; color: #666; font-size: 0.9em;">... and ${emails.length - 5} more emails</div>`;
                }
                
                container.innerHTML = html;
            }
            
            async function toggleSubject(subject) {
                try {
                    const response = await fetch(`/subject/${encodeURIComponent(subject)}/toggle`, { method: 'POST' });
                    const result = await response.json();
                    if (response.ok) {
                        showAlert(`${subject} ${result.status}!`, 'success');
                        loadData();
                    } else {
                        showAlert(result.error, 'danger');
                    }
                } catch (error) {
                    showAlert('Network error', 'danger');
                }
            }
            
            function showAlert(message, type) {
                const alerts = document.getElementById('alerts');
                const alert = document.createElement('div');
                alert.className = `alert alert-${type}`;
                alert.textContent = message;
                alerts.appendChild(alert);
                setTimeout(() => alert.remove(), 5000);
            }
        </script>
    </body>
    </html>
    ''')

@app.route('/')
def index():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Subject-Based Event System</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #333; text-align: center; margin-bottom: 30px; }
            .btn { background: #007bff; color: white; padding: 15px 30px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; text-decoration: none; display: inline-block; margin: 10px 5px; }
            .btn:hover { background: #0056b3; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎯 Subject-Based Event System</h1>
            <p style="text-align: center; color: #666; margin-bottom: 30px;">
                Participants can only attend events for their registered subject
            </p>
            <div style="text-align: center;">
                <a href="/dashboard" class="btn">📊 Open Dashboard</a>
            </div>
        </div>
    </body>
    </html>
    ''')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
