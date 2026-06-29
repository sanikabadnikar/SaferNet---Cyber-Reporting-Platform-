import os
import unittest
import sqlite3
from app import app, get_db, DATABASE
from werkzeug.security import generate_password_hash

class SITAntiRaggingTestCase(unittest.TestCase):
    
    def setUp(self):
        # Configure app for testing
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        
        # Clear/Reset test database tables
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM students")
        cursor.execute("DELETE FROM complaints")
        cursor.execute("DELETE FROM admin")
        
        # Seed default Admin
        hashed_password = generate_password_hash('Admin Password', method='pbkdf2:sha256')
        cursor.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ('Admin', hashed_password))
        conn.commit()
        conn.close()

    def tearDown(self):
        pass

    def test_welcome_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Sharad Institute', response.data)
        self.assertIn(b'Anti-Ragging', response.data)

    def test_student_registration_and_login(self):
        # 1. Register student
        reg_data = {
            'name': 'Test Student',
            'prn': '23110001',
            'email': 'student@sit.edu',
            'mobile': '9876543210',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        response = self.client.post('/register', data=reg_data, follow_redirects=True)
        self.assertIn(b'Registration successful', response.data)
        
        # 2. Duplicate registration check (should fail)
        response = self.client.post('/register', data=reg_data, follow_redirects=True)
        self.assertIn(b'PRN Number is already registered', response.data)

        # 3. Successful login
        login_data = {
            'prn': '23110001',
            'password': 'password123'
        }
        response = self.client.post('/login', data=login_data, follow_redirects=True)
        self.assertIn(b'Welcome back, Test Student!', response.data)
        self.assertIn(b'Incident History Log', response.data)

        # Logout student to allow checking credentials validations on next request
        self.client.get('/logout', follow_redirects=True)

        # 4. Failed login check
        bad_login = {
            'prn': '23110001',
            'password': 'wrongpassword'
        }
        response = self.client.post('/login', data=bad_login, follow_redirects=True)
        self.assertIn(b'Invalid PRN or Password', response.data)

    def test_complaint_submission_and_isolation(self):
        # Register and log in a student
        self.client.post('/register', data={
            'name': 'Student A',
            'prn': 'PRN001',
            'email': 'stud_a@sit.edu',
            'mobile': '9999999991',
            'password': 'studentpass',
            'confirm_password': 'studentpass'
        })
        self.client.post('/login', data={'prn': 'PRN001', 'password': 'studentpass'})

        # Submit Complaint
        complaint_data = {
            'title': 'Ragging near Workshop',
            'description': 'Some seniors were teasing freshers.',
            'date': '2026-06-02',
            'location': 'Workshop block',
            'anonymous': '1' # Anonymous report
        }
        response = self.client.post('/complaint', data=complaint_data, follow_redirects=True)
        self.assertIn(b'Your complaint has been submitted securely', response.data)

        # Verify it appears in Student A's dashboard
        response = self.client.get('/dashboard')
        self.assertIn(b'Ragging near Workshop', response.data)
        self.assertIn(b'Submitted', response.data)

        # Log out Student A and create Student B
        self.client.get('/logout')
        self.client.post('/register', data={
            'name': 'Student B',
            'prn': 'PRN002',
            'email': 'stud_b@sit.edu',
            'mobile': '9999999992',
            'password': 'studentpass',
            'confirm_password': 'studentpass'
        })
        self.client.post('/login', data={'prn': 'PRN002', 'password': 'studentpass'})

        # Student B dashboard should be clean and not show Student A's complaints
        response = self.client.get('/dashboard')
        self.assertNotIn(b'Ragging near Workshop', response.data)
        self.assertIn(b'No complaints filed yet', response.data)

    def test_admin_dashboard_and_crud(self):
        # 1. Admin login check
        admin_login = {
            'username': 'Admin',
            'password': 'Admin Password'
        }
        response = self.client.post('/admin/login', data=admin_login, follow_redirects=True)
        self.assertIn(b'Teacher Workspace', response.data)
        self.assertIn(b'Registered Students', response.data)

        # 2. Add student through admin CRUD
        student_crud_data = {
            'name': 'CRUD Student',
            'prn': 'PRN_CRUD_01',
            'email': 'crud@sit.edu',
            'mobile': '8888888888',
            'password': 'crudpassword'
        }
        response = self.client.post('/admin/student/add', data=student_crud_data, follow_redirects=True)
        self.assertIn(b'Student CRUD Student added successfully', response.data)

        # Verify added student exists in database
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students WHERE prn = ?", ('PRN_CRUD_01',))
        student = cursor.fetchone()
        self.assertIsNotNone(student)
        self.assertEqual(student['name'], 'CRUD Student')

        # 3. Update student through admin CRUD
        update_data = {
            'name': 'CRUD Student Updated',
            'prn': 'PRN_CRUD_01_EDIT',
            'email': 'crud_edit@sit.edu',
            'mobile': '7777777777',
            'password': '' # Leave password empty (keep old password)
        }
        response = self.client.post(f"/admin/student/{student['id']}/update", data=update_data, follow_redirects=True)
        self.assertIn(b'Student record updated successfully', response.data)

        cursor.execute("SELECT * FROM students WHERE id = ?", (student['id'],))
        updated_student = cursor.fetchone()
        self.assertEqual(updated_student['name'], 'CRUD Student Updated')
        
        conn.close()

if __name__ == '__main__':
    unittest.main()
