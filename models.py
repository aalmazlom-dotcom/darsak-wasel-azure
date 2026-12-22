from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)


class Lesson(db.Model):
    __tablename__ = "lessons"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    course = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    pdf_name = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assignments = db.relationship(
        "Assignment", order_by="Assignment.id", lazy="selectin", viewonly=True
    )


class Assignment(db.Model):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    details = db.Column(db.Text, default="")
    due_date = db.Column(db.Date)
    lesson_id = db.Column(db.Integer, db.ForeignKey("lessons.id"), nullable=False)


class Submission(db.Model):
    __tablename__ = "submissions"
    __table_args__ = (db.UniqueConstraint("assignment_id", "student_id"),)

    id = db.Column(db.Integer, primary_key=True)
    answer = db.Column(db.Text, default="")
    pdf_name = db.Column(db.String(255))
    submitted_at = db.Column(db.DateTime, server_default=db.func.now())
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignments.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)