import os
import secrets
from datetime import date
from io import BytesIO

from flask import Flask, jsonify, request, send_file, session
from werkzeug.security import check_password_hash
from models import Assignment, Lesson, Submission, User, db
from storage import delete_pdf, read_pdf, save_pdf
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///darsak.db"
)
db.init_app(app)

with app.app_context():
    db.create_all()


# ---------- Helpers ----------

def lesson_to_dict(lesson):
    return {
        "id": lesson.id,
        "title": lesson.title,
        "course": lesson.course,
        "description": lesson.description,
        "pdf_name": lesson.pdf_name,
        "teacher_id": lesson.teacher_id,
        "assignments": [assignment_to_dict(item) for item in lesson.assignments],
    }


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return db.session.get(User, user_id)


def teacher_error(lesson=None):
    user = current_user()
    if user is None:
        return jsonify(error="Please log in"), 401
    if user.role != "teacher":
        return jsonify(error="Teachers only"), 403
    if lesson is not None and lesson.teacher_id != user.id:
        return jsonify(error="This is not your lesson"), 403
    return None


def read_lesson_data():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    course = str(data.get("course", "")).strip()
    description = str(data.get("description", "")).strip()
    if not title or not course or len(title) > 200 or len(course) > 100:
        return None
    return {"title": title, "course": course, "description": description}


# ---------- Login ----------

@app.get("/api/health")
def health():
    return jsonify(status="ok", app="Darsak Wasel")


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = db.session.query(User).filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify(error="Wrong email or password"), 401

    session.clear()
    session["user_id"] = user.id
    return jsonify(id=user.id, name=user.name, role=user.role)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(message="Logged out")


@app.get("/api/me")
def me():
    user = current_user()
    if user is None:
        return jsonify(error="Please log in"), 401
    return jsonify(id=user.id, name=user.name, role=user.role)


# ---------- Lessons ----------

@app.get("/api/lessons")
def list_lessons():
    lessons = db.session.query(Lesson).order_by(Lesson.id).all()
    return jsonify([lesson_to_dict(lesson) for lesson in lessons])


@app.get("/api/lessons/<int:lesson_id>")
def get_lesson(lesson_id):
    lesson = db.session.get(Lesson, lesson_id)
    if lesson is None:
        return jsonify(error="Lesson not found"), 404
    return jsonify(lesson_to_dict(lesson))


@app.post("/api/lessons")
def create_lesson():
    error = teacher_error()
    if error:
        return error
    data = read_lesson_data()
    if data is None:
        return jsonify(error="Title and course are required"), 400

    lesson = Lesson(teacher_id=current_user().id, **data)
    db.session.add(lesson)
    db.session.commit()
    return jsonify(lesson_to_dict(lesson)), 201


@app.put("/api/lessons/<int:lesson_id>")
def update_lesson(lesson_id):
    lesson = db.session.get(Lesson, lesson_id)
    error = teacher_error(lesson)
    if error:
        return error
    if lesson is None:
        return jsonify(error="Lesson not found"), 404
    data = read_lesson_data()
    if data is None:
        return jsonify(error="Title and course are required"), 400

    lesson.title = data["title"]
    lesson.course = data["course"]
    lesson.description = data["description"]
    db.session.commit()
    return jsonify(lesson_to_dict(lesson))


@app.delete("/api/lessons/<int:lesson_id>")
def delete_lesson(lesson_id):
    lesson = db.session.get(Lesson, lesson_id)
    error = teacher_error(lesson)
    if error:
        return error
    if lesson is None:
        return jsonify(error="Lesson not found"), 404
        delete_submissions([item.id for item in lesson.assignments])
    db.session.query(Assignment).filter_by(lesson_id=lesson.id).delete()
    db.session.delete(lesson)
    db.session.commit()
    delete_pdf(lesson_id)
    return jsonify(message="Lesson deleted")


# ---------- PDF files ----------

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


@app.errorhandler(413)
def file_too_large(error):
    return jsonify(error="File is too large (max 10 MB)"), 413


@app.post("/api/lessons/<int:lesson_id>/pdf")
def upload_pdf(lesson_id):
    lesson = db.session.get(Lesson, lesson_id)
    error = teacher_error(lesson)
    if error:
        return error
    if lesson is None:
        return jsonify(error="Lesson not found"), 404

    file = request.files.get("pdf")
    data = file.read() if file else b""
    if not data.startswith(b"%PDF-"):
        return jsonify(error="Please choose a PDF file"), 400

    save_pdf(lesson_id, data)
    lesson.pdf_name = file.filename[-255:]
    db.session.commit()
    return jsonify(lesson_to_dict(lesson))


@app.get("/api/lessons/<int:lesson_id>/pdf")
def download_pdf(lesson_id):
    if current_user() is None:
        return jsonify(error="Please log in"), 401
    lesson = db.session.get(Lesson, lesson_id)
    if lesson is None or not lesson.pdf_name:
        return jsonify(error="PDF not found"), 404

    return send_file(
        BytesIO(read_pdf(lesson_id)),
        mimetype="application/pdf",
        download_name=lesson.pdf_name,
    )
# ---------- Assignments ----------

def assignment_to_dict(item):
    return {
        "id": item.id,
        "title": item.title,
        "details": item.details,
        "due_date": item.due_date.isoformat() if item.due_date else None,
    }


@app.post("/api/lessons/<int:lesson_id>/assignments")
def create_assignment(lesson_id):
    lesson = db.session.get(Lesson, lesson_id)
    error = teacher_error(lesson)
    if error:
        return error
    if lesson is None:
        return jsonify(error="Lesson not found"), 404

    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    details = str(data.get("details", "")).strip()
    try:
        due_date = date.fromisoformat(str(data.get("due_date", "")))
    except ValueError:
        return jsonify(error="Please choose a valid date"), 400
    if not title or len(title) > 200:
        return jsonify(error="Title is required"), 400

    item = Assignment(
        title=title, details=details, due_date=due_date, lesson_id=lesson_id
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(assignment_to_dict(item)), 201


@app.delete("/api/assignments/<int:assignment_id>")
def delete_assignment(assignment_id):
    item = db.session.get(Assignment, assignment_id)
    lesson = db.session.get(Lesson, item.lesson_id) if item else None
    error = teacher_error(lesson)
    if error:
        return error
    if item is None:
        return jsonify(error="Assignment not found"), 404

    delete_submissions([item.id])
    db.session.delete(item)
    db.session.commit()
    return jsonify(message="Assignment deleted")

# ---------- Submissions ----------

def submission_to_dict(submission):
    student = db.session.get(User, submission.student_id)
    return {
        "id": submission.id,
        "student": student.name,
        "answer": submission.answer,
        "pdf_name": submission.pdf_name,
        "submitted_at": submission.submitted_at.isoformat(),
    }


def delete_submissions(assignment_ids):
    submissions = db.session.query(Submission).filter(
        Submission.assignment_id.in_(assignment_ids)
    )
    for submission in submissions.all():
        delete_pdf(f"submission-{submission.id}")
        db.session.delete(submission)
    db.session.flush()


@app.post("/api/assignments/<int:assignment_id>/submission")
def submit_answer(assignment_id):
    user = current_user()
    if user is None:
        return jsonify(error="Please log in"), 401
    if user.role != "student":
        return jsonify(error="Students only"), 403
    if db.session.get(Assignment, assignment_id) is None:
        return jsonify(error="Assignment not found"), 404

    answer = request.form.get("answer", "").strip()
    file = request.files.get("pdf")
    data = file.read() if file else b""
    if data and not data.startswith(b"%PDF-"):
        return jsonify(error="Please choose a PDF file"), 400
    if not answer and not data:
        return jsonify(error="Write an answer or choose a PDF"), 400

    submission = db.session.query(Submission).filter_by(
        assignment_id=assignment_id, student_id=user.id
    ).first()
    if submission is None:
        submission = Submission(assignment_id=assignment_id, student_id=user.id)
        db.session.add(submission)

    submission.answer = answer
    submission.submitted_at = db.func.now()
    db.session.flush()
    if data:
        save_pdf(f"submission-{submission.id}", data)
        submission.pdf_name = file.filename[-255:]
    db.session.commit()
    return jsonify(submission_to_dict(submission)), 201


@app.get("/api/assignments/<int:assignment_id>/submissions")
def list_submissions(assignment_id):
    user = current_user()
    if user is None:
        return jsonify(error="Please log in"), 401
    item = db.session.get(Assignment, assignment_id)
    if item is None:
        return jsonify(error="Assignment not found"), 404

    query = db.session.query(Submission).filter_by(assignment_id=assignment_id)
    if user.role == "student":
        query = query.filter_by(student_id=user.id)
    else:
        error = teacher_error(db.session.get(Lesson, item.lesson_id))
        if error:
            return error
    submissions = query.order_by(Submission.id).all()
    return jsonify([submission_to_dict(submission) for submission in submissions])


@app.get("/api/submissions/<int:submission_id>/pdf")
def download_submission(submission_id):
    user = current_user()
    if user is None:
        return jsonify(error="Please log in"), 401
    submission = db.session.get(Submission, submission_id)
    if submission is None or not submission.pdf_name:
        return jsonify(error="PDF not found"), 404
    if submission.student_id != user.id:
        item = db.session.get(Assignment, submission.assignment_id)
        error = teacher_error(db.session.get(Lesson, item.lesson_id))
        if error:
            return error

    return send_file(
        BytesIO(read_pdf(f"submission-{submission.id}")),
        mimetype="application/pdf",
        download_name=submission.pdf_name,
    )# ---------- Web page ----------

@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/sw.js")
def service_worker():
    response = app.send_static_file("sw.js")
    response.mimetype = "text/javascript"
    return response
if __name__ == "__main__":
    app.run(debug=True)