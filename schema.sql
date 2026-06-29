-- Database schema for SIT Anti-Ragging Reporting System

-- Drop tables if they exist to allow clean reset
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS complaints;
DROP TABLE IF EXISTS admin;

-- Students Table
CREATE TABLE students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    prn TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    mobile TEXT NOT NULL,
    password TEXT NOT NULL
);

-- Complaints Table
CREATE TABLE complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prn TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    evidence_file TEXT, -- Can store path of uploaded file
    date TEXT NOT NULL, -- Date of incident
    status TEXT NOT NULL DEFAULT 'Submitted', -- 'Submitted', 'Under Review', 'Resolved'
    location TEXT,
    anonymous INTEGER DEFAULT 0, -- 0 = No, 1 = Yes
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(prn) REFERENCES students(prn) ON DELETE CASCADE
);

-- Admin Table
CREATE TABLE admin (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);
