from getpass import getpass
from io import BytesIO

from app import app

password = getpass("Demo password: ")


def login(email):
    client = app.test_client()
    client.post("/api/login", json={"email": email, "password": password})
    return client


def upload(client, content, name):
    return client.post(url, data={"pdf": (BytesIO(content), name)})


teacher = login("teacher1@example.com")
student = login("student1@example.com")
visitor = app.test_client()

lesson = teacher.post("/api/lessons", json={"title": "PDF Test", "course": "Testing"}).get_json()
url = f"/api/lessons/{lesson['id']}/pdf"

print("Teacher uploads text file:", upload(teacher, b"hello", "notes.txt").status_code)
print("Student uploads PDF:", upload(student, b"%PDF-1.4 test", "notes.pdf").status_code)
print("Teacher uploads PDF:", upload(teacher, b"%PDF-1.4 test", "notes.pdf").status_code)
print("Visitor downloads:", visitor.get(url).status_code)
r = student.get(url)
print("Student downloads:", r.status_code, r.mimetype)
print("Delete test lesson:", teacher.delete(f"/api/lessons/{lesson['id']}").status_code)