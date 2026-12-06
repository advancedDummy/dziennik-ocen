from fastapi import FastAPI, HTTPException, Query
# HTTPException - błędy HTTP
# Query - odczyt parametru ?changed_by=... przy usuwaniu

from fastapi.middleware.cors import CORSMiddleware
# CORSMiddleware zezwala przeglądarce na komunikację z backendem działającym na innym porcie/domenie (domyślnie jest to blokowane)

from pydantic import BaseModel, Field
# BaseModel do stworzenia schematów danych (klasy bazowej) i konwertowania JSONów na obiekty pythona i weryfikowania ich typów

import psycopg2
# komunikacja z bazą PostgreSQL

from psycopg2.extras import RealDictCursor
# RealDictCursor do zwracania wyników z bazy jako słownik zamiast krotki

import os
# do odczytu sciezki do .env


app = FastAPI()

# Polityka CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # zezwolenie na zapytania z DOWOLNEGO adresu
    allow_methods=["*"], # zezwolenie na wszytkie metody HTTP (GET, POST, PUT, DELETE)
    allow_headers=["*"], # Zezwala na dowolne nagłówki
)

ALLOWED_GRADES = [2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]


# funkcja tworząca połączenie z bazą
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "db"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),   # po lewej wartość która ma zostać odczytana
            dbname=os.getenv("DB_NAME", "dziennik"),        # po prawej wartość która zostanie odczytana w przypadku błędu odczytu (np. brak .env)
            port=os.getenv("DB_PORT", "5432")
        )
        return conn
    except Exception as e:
        print(f"Błąd połączenia z bazą: {e}")
        return None


# === ENDPOINTY ===

# --- /health ---
@app.get("/health")
def health_check():
    conn = get_db_connection()
    if conn:
        conn.close() # Zamykanie połączenie od razu żeby nie zapchać bazy
        return {"status": "ok", "db": "connected"}
    
    # jesli zwroci None podnosimy kod 500
    raise HTTPException(status_code=500, detail="Database not connected")


# --- GET: lista zasobów (pobieranie uczniów) ---
@app.get("/api/students")
def get_students():
    conn = get_db_connection()
    
    cursor = conn.cursor(cursor_factory=RealDictCursor) # RealDictCursor zmienia dane na słownik zamiast krotki
    cursor.execute("SELECT * FROM students ORDER BY id ASC;")
    students = cursor.fetchall()        # fetchall() pobiera wszystkie znalezione wiersze jako listę słowników
    conn.close()
    # FastAPI zamieni listę słowników na format JSON
    return students


# --- GET: pojedynczy zasób (Pobieranie ucznia + jego ocen) ---
@app.get("/api/students/{student_id}")      # np. /api/students/5
def get_student(student_id: int):           
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # %s w zapytaniu SQL jest bezpieczniejsze niż f-stringi
    cursor.execute("SELECT * FROM students WHERE id = %s;", (student_id,))
    
    student = cursor.fetchone()     # fetchone() pobiera tylko jeden wiersz lub None
    
    if not student:
        conn.close()
        # błąd 404 (Not Found) jesli nie ma takiego ucznia
        raise HTTPException(status_code=404, detail="Nie znaleziono takiego ucznia")    
        
    # drugie zapytanie o aktywne oceny (pomijamy miękko usunięte: is_deleted = TRUE)
    cursor.execute("SELECT * FROM grades WHERE student_id = %s AND is_deleted = FALSE ORDER BY id ASC;", (student_id,))
    student['grades'] = cursor.fetchall()           # wklejenie w nowym 'grades' listy ocen
    conn.close()
    return student


# === MODELE PYDANTIC ===
# Klasa wymuszająca prawidłowe wejscie JSON
class GradeCreate(BaseModel):
    student_id: int 
    subject: str = Field(..., min_length=1)
    grade: float
    changed_by: str = Field(default="Nauczyciel", min_length=1)


class GradeUpdate(BaseModel):
    grade: float
    changed_by: str = Field(default="Nauczyciel", min_length=1)


# --- POST: dodawanie nowej oceny ---
# zmiana na 201 (utworzono) z domyślnego 200
@app.post("/api/grades", status_code=201)
def add_grade(grade_data: GradeCreate): # sprawdzenie zgodnosci z GradeCreate
    
    if grade_data.grade not in ALLOWED_GRADES:
        raise HTTPException(status_code=400, detail="Nieprawidłowa wartość oceny.")     # błąd 400 w przypadku złych danych

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # RETURNING id - na koniec wstawiania baza zwróci nowe ID tego wpisu
        cursor.execute(
            "INSERT INTO grades (student_id, subject, grade) VALUES (%s, %s, %s) RETURNING id;",
            (grade_data.student_id, grade_data.subject, grade_data.grade)
        )
        new_id = cursor.fetchone()[0]   # pobranie nowego ID

        # Zapis zdarzenia w tabeli historii zmian
        cursor.execute(
            "INSERT INTO grades_history (grade_id, action, old_grade, new_grade, changed_by) VALUES (%s, 'DODANO', NULL, %s, %s);",
            (new_id, grade_data.grade, grade_data.changed_by)
        )
        
        conn.commit()       # zatwierdzenie zapisu

    except Exception as e: 
        conn.rollback()     # reset Transakcji po błędzie - żeby się nie zawiesiła od zepsutych w połowie pytań
        raise HTTPException(status_code=400, detail="Błąd przy dodawaniu oceny, sprawdź czy student istnieje.")
    finally:
        conn.close()   

    return {"message": "Dodano ocenę", "id": new_id}


# --- PUT: edycja oceny i wpis w historii ---
@app.put("/api/grades/{grade_id}")
def update_grade(grade_id: int, grade_data: GradeUpdate):
    if grade_data.grade not in ALLOWED_GRADES:
        raise HTTPException(status_code=400, detail="Nieprawidłowa wartość oceny.")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT grade FROM grades WHERE id = %s AND is_deleted = FALSE;", (grade_id,))
        existing = cursor.fetchone()

        if not existing:
            raise HTTPException(status_code=404, detail="Ocena nie istnieje")

        old_grade = float(existing[0])

        cursor.execute("UPDATE grades SET grade = %s WHERE id = %s;", (grade_data.grade, grade_id))
        cursor.execute(
            "INSERT INTO grades_history (grade_id, action, old_grade, new_grade, changed_by) VALUES (%s, 'ZMIENIONO', %s, %s, %s);",
            (grade_id, old_grade, grade_data.grade, grade_data.changed_by)
        )

        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Błąd przy aktualizacji oceny.")
    finally:
        conn.close()

    return {"message": "Zaktualizowano ocenę", "id": grade_id}


# --- DELETE: miękkie usuwanie oceny (archiwizacja) i wpis w historii ---
@app.delete("/api/grades/{grade_id}")
def delete_grade(grade_id: int, changed_by: str = Query(default="Nauczyciel", min_length=1)):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Zamiast DELETE zrobilem is_deleted = TRUE czylii to miękkie usuwanie
        cursor.execute(
            "UPDATE grades SET is_deleted = TRUE WHERE id = %s AND is_deleted = FALSE RETURNING grade;",
            (grade_id,)
        )
        deleted = cursor.fetchone()

        # kod 404 jesli nic nie usunieto
        if not deleted:
            raise HTTPException(status_code=404, detail="Ocena nie istnieje")

        old_grade = float(deleted[0])

        # Zapis zdarzenia usuniecia w tabeli historii zmain
        cursor.execute(
            "INSERT INTO grades_history (grade_id, action, old_grade, new_grade, changed_by) VALUES (%s, 'USUNIETO', %s, NULL, %s);",
            (grade_id, old_grade, changed_by)
        )

        conn.commit() # Zatwierdzenie usuniecia i wpisu w historii
    except HTTPException:
        conn.rollback()
        raise
    finally:
        conn.close()
        
    return {"message": "Usunięto ocenę"}


# --- GET: historia zmian rekordu ---
@app.get("/api/grades/{grade_id}/history")
def get_grade_history(grade_id: int):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("SELECT id, subject FROM grades WHERE id = %s;", (grade_id,))
    grade = cursor.fetchone()

    if not grade:
        conn.close()
        raise HTTPException(status_code=404, detail="Ocena nie istnieje")

    cursor.execute(
        "SELECT * FROM grades_history WHERE grade_id = %s ORDER BY changed_at ASC, id ASC;",
        (grade_id,)
    )
    history = cursor.fetchall()
    conn.close()

    return {
        "grade_id": grade_id,
        "subject": grade["subject"],
        "history": history
    }