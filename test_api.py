from getpass import getpass

from app import app

password = getpass("Demo password: ")
new_lesson = {"title": "Test Lesson", "course": "Testing", "description": "Temporary"}


def login(email):
    client = app.test_client()
    r = client.post("/api/login", json={"email": email, "password": password})
    print("Login", email, r.status_code)
    return client


visitor = app.test_client()
print("Visitor adds lesson:", visitor.post("/api/lessons", json=new_lesson).status_code)

student = login("student1@example.com")
print("Student adds lesson:", student.post("/api/lessons", json=new_lesson).status_code)

teacher = login("teacher1@example.com")
r = teacher.post("/api/lessons", json=new_lesson)
print("Teacher adds lesson:", r.status_code)
url = f"/api/lessons/{r.get_json().get('id')}"

new_lesson["title"] = "Test Lesson Updated"
print("Teacher updates lesson:", teacher.put(url, json=new_lesson).status_code)

other = login("teacher2@example.com")
print("Other teacher deletes it:", other.delete(url).status_code)

print("Teacher deletes lesson:", teacher.delete(url).status_code)
print("Lesson after delete:", teacher.get(url).status_code)