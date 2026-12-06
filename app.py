import os
from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "student_db")
    )

@app.route("/")
def index():
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students ORDER BY id DESC")
        students = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template("index.html", students=students)
    except Error as e:
        return render_template("error.html", error=str(e)), 500

@app.route("/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        course = request.form.get("course", "").strip()
        city = request.form.get("city", "").strip()
        if not all([name, email, course, city]):
            flash("Please fill in all fields.", "error")
            return redirect(url_for("add_student"))
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO students (name, email, course, city) VALUES (%s, %s, %s, %s)",
                (name, email, course, city)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash("Student added successfully.", "success")
            return redirect(url_for("index"))
        except Error as e:
            flash(f"Database error: {e}", "error")
    return render_template("form.html", mode="Add", student=None)

@app.route("/edit/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE id = %s", (student_id,))
        student = cursor.fetchone()
        cursor.close()
        conn.close()
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("index"))
    except Error as e:
        return render_template("error.html", error=str(e)), 500

    if request.method == "POST":
        values = (
            request.form.get("name", "").strip(),
            request.form.get("email", "").strip(),
            request.form.get("course", "").strip(),
            request.form.get("city", "").strip(),
            student_id
        )
        if not all(values[:4]):
            flash("Please fill in all fields.", "error")
            return redirect(url_for("edit_student", student_id=student_id))
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE students SET name=%s, email=%s, course=%s, city=%s WHERE id=%s",
                values
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash("Student updated successfully.", "success")
            return redirect(url_for("index"))
        except Error as e:
            flash(f"Database error: {e}", "error")
    return render_template("form.html", mode="Edit", student=student)

@app.route("/delete/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Student deleted.", "success")
    except Error as e:
        flash(f"Database error: {e}", "error")
    return redirect(url_for("index"))

@app.route("/health")
def health():
    return {"status": "ok", "application": "Student Management System"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
