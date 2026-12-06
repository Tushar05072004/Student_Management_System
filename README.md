# Student Management System

A beginner-friendly CRUD web application built with Python Flask and MySQL. It is intended for local practice and deployment on AWS EC2 with Amazon RDS for MySQL.

## Features
- Add, view, edit and delete student records
- MySQL database integration
- Environment-based database configuration
- Health endpoint at `/health`
- Gunicorn included for production-style serving

## Project structure
```text
Student_Management_System/
├── app.py
├── database.sql
├── requirements.txt
├── .env.example
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── form.html
│   └── error.html
└── static/
    └── style.css
```

## Run locally (Windows Git Bash / Linux)

1. Install Python 3.10 or newer and MySQL 8.
2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   source venv/Scripts/activate   # Windows Git Bash
   # Linux: source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create the database and sample records:

   ```bash
   mysql -u root -p < database.sql
   ```

5. Create your environment file:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set your MySQL password.

6. Start the application:

   ```bash
   python app.py
   ```

7. Open `http://127.0.0.1:5000`.

## AWS deployment notes

- Launch an EC2 instance in your chosen VPC.
- Install Python and required system packages.
- Place this project on the EC2 instance.
- Create an Amazon RDS for MySQL database and run `database.sql` against it.
- Set `DB_HOST` to the RDS endpoint, and set `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in the EC2 environment.
- Allow inbound TCP 3306 to the RDS security group only from the EC2 security group. Do not expose MySQL publicly.
- For a production-style process, run:

  ```bash
  gunicorn --bind 0.0.0.0:5000 app:app
  ```

- Restrict application access with security groups. For a public production deployment, use HTTPS and a reverse proxy/load balancer.

## Important security notes
- Never upload `.env` or real passwords to GitHub.
- Change `SECRET_KEY` before deployment.
- This starter project does not implement login/authentication; do not use it for real student personal data.
- AWS resources such as EC2, RDS, EFS, AWS Backup, snapshots and cross-region copies may incur charges. Check pricing and delete resources when finished.
