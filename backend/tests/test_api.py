import os
import pytest
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def any_student_id():
    r = client.get("/api/students")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 1
    return data[0]["id"]


def create_grade(student_id=None, subject="TestSubject", grade=4.0, changed_by="Tester"):
    if student_id is None:
        student_id = any_student_id()
    r = client.post(
        "/api/grades",
        json={
            "student_id": student_id,
            "subject": subject,
            "grade": grade,
            "changed_by": changed_by,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ========== /health ==========

def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db"] == "connected"


# ========== GET /api/students ==========

def test_get_students_list():
    r = client.get("/api/students")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "id" in data[0]
    assert "first_name" in data[0]
    assert "last_name" in data[0]


# ========== GET /api/students/{id} ==========

def test_get_student_ok():
    sid = any_student_id()
    r = client.get(f"/api/students/{sid}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == sid
    assert "grades" in body
    assert isinstance(body["grades"], list)


def test_get_student_not_found():
    r = client.get("/api/students/999999")
    assert r.status_code == 404
    assert "detail" in r.json()


# ========== POST /api/grades ==========

def test_post_grade_ok():
    sid = any_student_id()
    r = client.post(
        "/api/grades",
        json={
            "student_id": sid,
            "subject": "Pytest Matematyka",
            "grade": 4.5,
            "changed_by": "Pytest Bot",
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert "id" in body
    assert body["message"] == "Dodano ocenę"


def test_post_grade_invalid_value():
    sid = any_student_id()
    r = client.post(
        "/api/grades",
        json={
            "student_id": sid,
            "subject": "Błędna",
            "grade": 6.0,  # niedozwolona
            "changed_by": "Pytest",
        },
    )
    assert r.status_code == 400


def test_post_grade_nonexistent_student():
    r = client.post(
        "/api/grades",
        json={
            "student_id": 999999,
            "subject": "Fizyka",
            "grade": 3.0,
            "changed_by": "Pytest",
        },
    )
    assert r.status_code == 400


# ========== PUT /api/grades/{id} ==========

def test_put_grade_ok():
    gid = create_grade(grade=3.0)
    r = client.put(
        f"/api/grades/{gid}",
        json={"grade": 4.0, "changed_by": "Pytest Editor"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == gid


def test_put_grade_invalid_value():
    gid = create_grade(grade=3.0)
    r = client.put(
        f"/api/grades/{gid}",
        json={"grade": 1.0, "changed_by": "Pytest"},
    )
    assert r.status_code == 400


def test_put_grade_not_found():
    r = client.put(
        "/api/grades/999999",
        json={"grade": 4.0, "changed_by": "Pytest"},
    )
    assert r.status_code == 404


# ========== DELETE /api/grades/{id} (miękkie) ==========

def test_delete_grade_ok():
    gid = create_grade(grade=3.5)
    r = client.delete(f"/api/grades/{gid}?changed_by=Pytest%20Delete")
    assert r.status_code == 200
    assert r.json()["message"] == "Usunięto ocenę"

    sid = any_student_id()
    student = client.get(f"/api/students/{sid}").json()
    active_ids = [g["id"] for g in student["grades"]]
    hist = client.get(f"/api/grades/{gid}/history")
    assert hist.status_code == 200
    actions = [h["action"] for h in hist.json()["history"]]
    assert "USUNIETO" in actions


def test_delete_grade_not_found():
    r = client.delete("/api/grades/999999?changed_by=Pytest")
    assert r.status_code == 404


def test_delete_already_deleted():
    gid = create_grade(grade=2.5)
    r1 = client.delete(f"/api/grades/{gid}?changed_by=Pytest")
    assert r1.status_code == 200
    r2 = client.delete(f"/api/grades/{gid}?changed_by=Pytest")
    assert r2.status_code == 404


# ========== GET /api/grades/{id}/history (zmiana od klienta) ==========

def test_grade_history_after_create_update_delete():
    gid = create_grade(grade=3.0, changed_by="Hist Create")

    r_up = client.put(
        f"/api/grades/{gid}",
        json={"grade": 4.5, "changed_by": "Hist Update"},
    )
    assert r_up.status_code == 200

    r_del = client.delete(f"/api/grades/{gid}?changed_by=Hist%20Delete")
    assert r_del.status_code == 200

    r = client.get(f"/api/grades/{gid}/history")
    assert r.status_code == 200
    body = r.json()
    assert body["grade_id"] == gid
    assert "subject" in body
    history = body["history"]
    assert len(history) >= 3

    actions = [h["action"] for h in history]
    assert "DODANO" in actions
    assert "ZMIENIONO" in actions
    assert "USUNIETO" in actions

    # sprawdzenie pól kto/kiedy
    for h in history:
        assert "changed_by" in h
        assert "changed_at" in h
        assert h["changed_by"]


def test_grade_history_not_found():
    r = client.get("/api/grades/999999/history")
    assert r.status_code == 404