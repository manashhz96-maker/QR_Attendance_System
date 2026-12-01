from flask import Flask, render_template, request, redirect, send_file
from flask_sqlalchemy import SQLAlchemy
import qrcode
import os
from datetime import datetime
import csv

app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# Student database table
class Student(db.Model):

	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(100), nullable=False)
	roll = db.Column(db.String(50), unique=True, nullable=False)
	department = db.Column(db.String(50), nullable=False)
	semester = db.Column(db.String(20), nullable=False)
	email = db.Column(db.String(100))
# Attendance database table
class Attendance(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    roll = db.Column(db.String(50), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    time = db.Column(db.String(20), nullable=False)

# Home page
@app.route("/")
def home():

    total_students = Student.query.count()
    total_attendance = Attendance.query.count()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_attendance=total_attendance
    )



# Student Registration and Search
@app.route("/students", methods=["GET", "POST"])
def students():

    if request.method == "POST":

        name = request.form["name"].strip()
        roll = request.form["roll"].strip()
        department = request.form["department"].strip()
        semester = request.form["semester"].strip()
        email = request.form["email"].strip()

        existing = Student.query.filter_by(roll=roll).first()

        if existing:
            return "This roll number is already registered!"

        new_student = Student(
            name=name,
            roll=roll,
            department=department,
            semester=semester,
            email=email
        )

        db.session.add(new_student)
        db.session.commit()

        return redirect("/students")

    search_query = request.args.get("search", "").strip()

    if search_query:
        all_students = Student.query.filter(
            (Student.name.ilike(f"%{search_query}%")) |
            (Student.roll.ilike(f"%{search_query}%"))
        ).all()
    else:
        all_students = Student.query.all()

    return render_template(
        "students.html",
        students=all_students,
        search_query=search_query
    )
# Delete Student
@app.route("/delete_student/<int:student_id>", methods=["POST"])
def delete_student(student_id):

    student = Student.query.get_or_404(student_id)

    attendance_exists = Attendance.query.filter_by(
        roll=student.roll
    ).first()

    if attendance_exists:
        return "Cannot delete student because attendance records exist!"

    db.session.delete(student)
    db.session.commit()

    return redirect("/students")


# Generate QR Code
@app.route("/generate_qr", methods=["GET", "POST"])
def generate_qr():

    if request.method == "POST":

        qr = qrcode.make("http://10.232.192.82:5000/mark_attendance")

        qr.save("static/qr_codes/attendance.png")

        return render_template("generate_qr.html", qr_generated=True)

    return render_template("generate_qr.html", qr_generated=False)
# Student Attendance Page
@app.route("/mark_attendance", methods=["GET", "POST"])
def mark_attendance():

    if request.method == "POST":

        roll = request.form["roll"].strip()

        student = Student.query.filter_by(roll=roll).first()

        if student:

            today = datetime.now().strftime("%Y-%m-%d")

            existing_attendance = Attendance.query.filter_by(
                roll=roll, date=today
            ).first()

            if existing_attendance:
                return "Attendance already marked today!"

            current_time = datetime.now().strftime("%H:%M:%S")

            attendance = Attendance(
                roll=roll,
                date=today,
                time=current_time
            )

            db.session.add(attendance)
            db.session.commit()

            return "Attendance Marked Successfully!"

        else:
            return "Student not found! Please check your roll number."

    return render_template("attendance.html")
# View Attendance Records
@app.route("/attendance_records")
def attendance_records():

    records = db.session.query(Attendance, Student).join(
        Student, Attendance.roll == Student.roll
    ).order_by(Attendance.id.desc()).all()

    return render_template(
        "attendance_records.html",
        records=records
    )
# Attendance Reports
@app.route("/reports", methods=["GET", "POST"])
def reports():

    selected_date = datetime.now().strftime("%Y-%m-%d")

    if request.method == "POST":
        selected_date = request.form["date"]

    records = db.session.query(Attendance, Student).join(
        Student, Attendance.roll == Student.roll
    ).filter(
        Attendance.date == selected_date
    ).all()

    return render_template(
        "reports.html",
        records=records,
        selected_date=selected_date
    )

# Export Attendance to CSV
@app.route("/export_attendance")
def export_attendance():

    records = db.session.query(Attendance, Student).join(
        Student, Attendance.roll == Student.roll
    ).all()

    with open("attendance_report.csv", "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "Student Name",
            "Roll Number",
            "Department",
            "Semester",
            "Date",
            "Time"
        ])

        for attendance, student in records:

            writer.writerow([
                student.name,
                student.roll,
                student.department,
                student.semester,
                attendance.date,
                attendance.time
            ])

    return send_file(
        "attendance_report.csv",
        as_attachment=True,
        download_name="Attendance_Report.csv",
        mimetype="text/csv"
    )

# Create Database Tables
with app.app_context():
    db.create_all()



# Run Website
if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
