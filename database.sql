CREATE DATABASE IF NOT EXISTS student_db;
USE student_db;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    course VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT IGNORE INTO students (name, email, course, city) VALUES
('Aarav Sharma', 'aarav@example.com', 'Data Analytics', 'Pune'),
('Priya Patil', 'priya@example.com', 'Python Development', 'Mumbai'),
('Rohan Deshmukh', 'rohan@example.com', 'Cloud Computing', 'Kolhapur');
