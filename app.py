import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'sit_anti_ragging_super_secret_key_12345'

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'database.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'mov', 'avi', 'pdf', 'doc', 'docx', 'txt', 'zip'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max limit

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Database helpers
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db_exists = os.path.exists(DATABASE)
    conn = get_db()
    cursor = conn.cursor()
    
    if not db_exists or True: # Force check tables existence
        # Check if tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='students'")
        if not cursor.fetchone():
            with open(os.path.join(BASE_DIR, 'schema.sql'), 'r') as f:
                conn.executescript(f.read())
            conn.commit()
            
    # Seed default Admin if not exists
    cursor.execute("SELECT * FROM admin WHERE username = ?", ('Admin',))
    if not cursor.fetchone():
        hashed_password = generate_password_hash('Admin Password', method='pbkdf2:sha256')
        cursor.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ('Admin', hashed_password))
        conn.commit()
        
    conn.close()

# Initialize DB on start
init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Auth Decorators
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                if role == 'admin':
                    return redirect(url_for('admin_login'))
                return redirect(url_for('login'))
            
            if role and session.get('role') != role:
                flash('Access denied. Insufficient permissions.', 'danger')
                if session.get('role') == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('student_dashboard'))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --- Welcome Page ---
@app.route('/')
def index():
    return render_template('welcome.html')

# --- Student Authentication ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'role' in session:
        if session['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        elif session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        prn = request.form.get('prn', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember')

        if not prn or not password:
            flash('PRN Number and Password are required.', 'danger')
            return render_template('login.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students WHERE prn = ?", (prn,))
        student = cursor.fetchone()
        conn.close()

        if student and check_password_hash(student['password'], password):
            session['user_id'] = student['id']
            session['prn'] = student['prn']
            session['name'] = student['name']
            session['role'] = 'student'
            if remember:
                session.permanent = True
            flash(f"Welcome back, {student['name']}!", 'success')
            return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid PRN or Password.', 'danger')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        prn = request.form.get('prn', '').strip()
        email = request.form.get('email', '').strip()
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validations
        if not (name and prn and email and mobile and password and confirm_password):
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        # Password strength check (at least 6 characters)
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')

        conn = get_db()
        cursor = conn.cursor()
        
        # Check unique PRN
        cursor.execute("SELECT id FROM students WHERE prn = ?", (prn,))
        if cursor.fetchone():
            conn.close()
            flash('PRN Number is already registered.', 'danger')
            return render_template('register.html')

        # Create student
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        try:
            cursor.execute(
                "INSERT INTO students (name, prn, email, mobile, password) VALUES (?, ?, ?, ?, ?)",
                (name, prn, email, mobile, hashed_password)
            )
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('An error occurred. Please try again.', 'danger')
        finally:
            conn.close()

    return render_template('register.html')

# --- Student Dashboard & Complaints ---
@app.route('/dashboard')
@login_required(role='student')
def student_dashboard():
    prn = session['prn']
    conn = get_db()
    cursor = conn.cursor()
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE prn = ?", (prn,))
    total_reports = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE prn = ? AND status = 'Submitted'", (prn,))
    pending_reports = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE prn = ? AND status = 'Under Review'", (prn,))
    review_reports = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE prn = ? AND status = 'Resolved'", (prn,))
    resolved_reports = cursor.fetchone()[0]
    
    # Combined pending reports (Submitted + Under Review)
    active_pending = pending_reports + review_reports

    # Fetch complaints list
    cursor.execute("SELECT * FROM complaints WHERE prn = ? ORDER BY id DESC", (prn,))
    complaints = cursor.fetchall()
    
    conn.close()
    
    return render_template('student_dashboard.html', 
                           total_reports=total_reports, 
                           pending_reports=active_pending, 
                           resolved_reports=resolved_reports, 
                           complaints=complaints)

@app.route('/complaint', methods=['GET', 'POST'])
@login_required(role='student')
def submit_complaint():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date = request.form.get('date', '').strip()
        location = request.form.get('location', '').strip()
        anonymous = 1 if request.form.get('anonymous') else 0
        prn = session['prn']

        if not (title and description and date and location):
            flash('All text fields are required.', 'danger')
            return render_template('complaint.html')

        # Handle file upload
        filename = None
        if 'evidence' in request.files:
            file = request.files['evidence']
            if file and file.filename != '':
                if allowed_file(file.filename):
                    file_ext = file.filename.rsplit('.', 1)[1].lower()
                    unique_filename = f"{uuid.uuid4().hex}_{int(datetime.now().timestamp())}.{file_ext}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
                    filename = unique_filename
                else:
                    flash('Invalid file extension. Upload images, videos, PDF, ZIP, DOC, or TXT only.', 'danger')
                    return render_template('complaint.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO complaints (prn, title, description, evidence_file, date, location, anonymous, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted')",
            (prn, title, description, filename, date, location, anonymous)
        )
        conn.commit()
        conn.close()

        flash('Your complaint has been submitted securely.', 'success')
        return redirect(url_for('student_dashboard'))

    return render_template('complaint.html')

# --- Admin Authentication ---
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'role' in session:
        if session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif session['role'] == 'student':
            return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Username and Password are required.', 'danger')
            return render_template('admin_login.html')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM admin WHERE username = ?", (username,))
        admin = cursor.fetchone()
        conn.close()

        if admin and check_password_hash(admin['password'], password):
            session['user_id'] = admin['id']
            session['username'] = admin['username']
            session['role'] = 'admin'
            flash('Welcome to the Teacher Dashboard.', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid Admin Credentials.', 'danger')

    return render_template('admin_login.html')

# --- Admin Dashboard ---
@app.route('/admin/dashboard')
@login_required(role='admin')
def admin_dashboard():
    conn = get_db()
    cursor = conn.cursor()

    # Aggregate Statistics
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints")
    total_complaints = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Submitted'")
    submitted_cases = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Under Review'")
    under_review_cases = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'")
    resolved_cases = cursor.fetchone()[0]
    
    pending_cases = submitted_cases + under_review_cases

    # Fetch Complaints joined with Students to show Student Details
    cursor.execute("""
        SELECT c.*, s.name as student_name, s.mobile as student_mobile, s.email as student_email 
        FROM complaints c 
        LEFT JOIN students s ON c.prn = s.prn 
        ORDER BY c.id DESC
    """)
    complaints = cursor.fetchall()

    # Fetch Students list for Student Management Panel
    cursor.execute("SELECT * FROM students ORDER BY id DESC")
    students = cursor.fetchall()

    # Data for analytics charts
    # Monthly complaints counts (Grouping by year-month)
    cursor.execute("""
        SELECT strftime('%Y-%m', date) as month_val, COUNT(*) as count_val 
        FROM complaints 
        GROUP BY month_val 
        ORDER BY month_val ASC 
        LIMIT 12
    """)
    monthly_data = cursor.fetchall()
    
    # Format monthly data for chart (fill in readable month names if available)
    months_labels = []
    months_counts = []
    for row in monthly_data:
        # Convert 2026-06 to June 2026 or keep it
        try:
            dt = datetime.strptime(row['month_val'], '%Y-%m')
            months_labels.append(dt.strftime('%b %Y'))
        except:
            months_labels.append(row['month_val'])
        months_counts.append(row['count_val'])

    # Category or Location breakdown (let's group by location for location chart)
    cursor.execute("SELECT location, COUNT(*) as count_val FROM complaints GROUP BY location ORDER BY count_val DESC LIMIT 6")
    location_data = cursor.fetchall()
    location_labels = [row['location'] for row in location_data]
    location_counts = [row['count_val'] for row in location_data]

    # Category breakdown (using Status breakdown as category breakdown for the requirements or status chart)
    status_labels = ['Submitted', 'Under Review', 'Resolved']
    status_counts = [submitted_cases, under_review_cases, resolved_cases]

    conn.close()

    return render_template(
        'admin_dashboard.html',
        total_students=total_students,
        total_complaints=total_complaints,
        pending_cases=pending_cases,
        resolved_cases=resolved_cases,
        complaints=complaints,
        students=students,
        months_labels=months_labels,
        months_counts=months_counts,
        location_labels=location_labels,
        location_counts=location_counts,
        status_labels=status_labels,
        status_counts=status_counts
    )

# --- Admin actions: Complaints ---
@app.route('/admin/complaint/<int:complaint_id>/status', methods=['POST'])
@login_required(role='admin')
def admin_update_complaint_status(complaint_id):
    new_status = request.form.get('status')
    if new_status not in ['Submitted', 'Under Review', 'Resolved']:
        return jsonify({'success': False, 'message': 'Invalid status value'}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE complaints SET status = ? WHERE id = ?", (new_status, complaint_id))
    conn.commit()
    conn.close()

    flash(f"Complaint ID {complaint_id} status updated to {new_status}.", 'success')
    return redirect(url_for('admin_dashboard') + '#complaints-tab')

@app.route('/admin/complaint/<int:complaint_id>/delete', methods=['POST'])
@login_required(role='admin')
def admin_delete_complaint(complaint_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # Find evidence file to clean up upload storage
    cursor.execute("SELECT evidence_file FROM complaints WHERE id = ?", (complaint_id,))
    row = cursor.fetchone()
    if row and row['evidence_file']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], row['evidence_file'])
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
                
    cursor.execute("DELETE FROM complaints WHERE id = ?", (complaint_id,))
    conn.commit()
    conn.close()

    flash(f"Complaint ID {complaint_id} has been deleted successfully.", 'success')
    return redirect(url_for('admin_dashboard') + '#complaints-tab')

# --- Admin actions: Student CRUD ---
@app.route('/admin/student/add', methods=['POST'])
@login_required(role='admin')
def admin_add_student():
    name = request.form.get('name', '').strip()
    prn = request.form.get('prn', '').strip()
    email = request.form.get('email', '').strip()
    mobile = request.form.get('mobile', '').strip()
    password = request.form.get('password', '')

    if not (name and prn and email and mobile and password):
        flash('All student fields are required for creation.', 'danger')
        return redirect(url_for('admin_dashboard') + '#students-tab')

    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO students (name, prn, email, mobile, password) VALUES (?, ?, ?, ?, ?)",
            (name, prn, email, mobile, hashed_password)
        )
        conn.commit()
        flash(f"Student {name} added successfully.", 'success')
    except sqlite3.IntegrityError:
        flash('PRN Number already exists in the system.', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_dashboard') + '#students-tab')

@app.route('/admin/student/<int:student_id>/update', methods=['POST'])
@login_required(role='admin')
def admin_update_student(student_id):
    name = request.form.get('name', '').strip()
    prn = request.form.get('prn', '').strip()
    email = request.form.get('email', '').strip()
    mobile = request.form.get('mobile', '').strip()
    password = request.form.get('password', '')

    if not (name and prn and email and mobile):
        flash('Name, PRN, Email, and Mobile are required.', 'danger')
        return redirect(url_for('admin_dashboard') + '#students-tab')

    conn = get_db()
    cursor = conn.cursor()
    
    # Check if updated PRN conflicts with another student
    cursor.execute("SELECT id FROM students WHERE prn = ? AND id != ?", (prn, student_id))
    if cursor.fetchone():
        conn.close()
        flash('PRN Number already conflicts with another student.', 'danger')
        return redirect(url_for('admin_dashboard') + '#students-tab')

    try:
        if password:
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            cursor.execute(
                "UPDATE students SET name = ?, prn = ?, email = ?, mobile = ?, password = ? WHERE id = ?",
                (name, prn, email, mobile, hashed_password, student_id)
            )
        else:
            cursor.execute(
                "UPDATE students SET name = ?, prn = ?, email = ?, mobile = ? WHERE id = ?",
                (name, prn, email, mobile, student_id)
            )
        conn.commit()
        flash(f"Student record updated successfully.", 'success')
    except Exception as e:
        flash(f"Error updating student: {str(e)}", 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_dashboard') + '#students-tab')

@app.route('/admin/student/<int:student_id>/delete', methods=['POST'])
@login_required(role='admin')
def admin_delete_student(student_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # Delete student (Cascade deletes complaints via database trigger or manual delete)
    # SQLite default FK cascade requires PRAGMA foreign_keys = ON; or manual delete.
    # Let's delete complaints manually to guarantee safety without setting foreign key pragmas in every connection.
    cursor.execute("SELECT prn FROM students WHERE id = ?", (student_id,))
    student_row = cursor.fetchone()
    if student_row:
        prn = student_row['prn']
        # Delete complaints files
        cursor.execute("SELECT evidence_file FROM complaints WHERE prn = ?", (prn,))
        files = cursor.fetchall()
        for f in files:
            if f['evidence_file']:
                try:
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], f['evidence_file']))
                except:
                    pass
        cursor.execute("DELETE FROM complaints WHERE prn = ?", (prn,))
        cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        flash('Student and all their submitted complaints deleted successfully.', 'success')
    else:
        flash('Student not found.', 'danger')
        
    conn.close()
    return redirect(url_for('admin_dashboard') + '#students-tab')

# --- Export Endpoint (CSV Export) ---
@app.route('/admin/export/csv')
@login_required(role='admin')
def admin_export_csv():
    import csv
    from io import StringIO
    from flask import make_response

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.prn, s.name as student_name, c.title, c.description, c.location, c.date, c.status, c.anonymous 
        FROM complaints c
        LEFT JOIN students s ON c.prn = s.prn
        ORDER BY c.id DESC
    """)
    complaints = cursor.fetchall()
    conn.close()

    si = StringIO()
    cw = csv.writer(si)
    # Write header
    cw.writerow(['Complaint ID', 'Student PRN', 'Student Name', 'Title', 'Description', 'Location', 'Date of Incident', 'Status', 'Is Anonymous'])
    
    for row in complaints:
        # Check anonymous flag and mask identity accordingly
        is_anon = row['anonymous']
        prn_val = "MASKED" if is_anon else row['prn']
        name_val = "Anonymous" if is_anon else row['student_name']
        cw.writerow([
            row['id'],
            prn_val,
            name_val,
            row['title'],
            row['description'],
            row['location'],
            row['date'],
            row['status'],
            'Yes' if is_anon else 'No'
        ])

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=SIT_AntiRagging_Report.csv"
    output.headers["Content-type"] = "text/csv"
    return output

# --- Logout ---
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Add host/port for convenient dev setup
    app.run(host='127.0.0.1', port=5000, debug=True)
