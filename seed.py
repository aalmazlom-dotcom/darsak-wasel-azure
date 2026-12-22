from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from app import app
from models import Assignment, Lesson, User, db

COURSES = {
    "Cloud Computing": ["Introduction to Cloud", "Service Models", "Virtual Machines", "Containers", "Cloud Storage", "Cloud Security"],
    "Databases": ["Relational Model", "SQL Basics", "Table Joins", "Normalization", "Indexes", "Transactions"],
    "Computer Networks": ["Network Layers", "IP Addressing", "Routing", "TCP and UDP", "DNS", "HTTP and HTTPS"],
    "Programming": ["Variables", "Conditions", "Loops", "Functions", "Lists", "Files"],
}

with app.app_context():
    if db.session.query(User).first():
        print("Data already exists")
        raise SystemExit

    password = input("Choose a demo password: ")

    teachers = []
    for i in range(1, 3):
        teachers.append(User(
            name=f"Demo Teacher {i}",
            email=f"teacher{i}@example.com",
            password_hash=generate_password_hash(password),
            role="teacher",
        ))
    db.session.add_all(teachers)

    for i in range(1, 11):
        db.session.add(User(
            name=f"Demo Student {i}",
            email=f"student{i}@example.com",
            password_hash=generate_password_hash(password),
            role="student",
        ))
    db.session.flush()

    number = 0
    for course, titles in COURSES.items():
        for title in titles:
            lesson = Lesson(
                title=title,
                course=course,
                description=f"Lecture notes about {title}.",
                teacher_id=teachers[number % 2].id,
            )
            db.session.add(lesson)
            db.session.flush()

            db.session.add(Assignment(
                title=f"Homework: {title}",
                details=f"Read the lesson and write a short summary of {title}.",
                due_date=date.today() + timedelta(days=7 + number),
                lesson_id=lesson.id,
            ))
            number += 1

    db.session.commit()

    total = sum(db.session.query(m).count() for m in (User, Lesson, Assignment))
    print("Total records:", total)