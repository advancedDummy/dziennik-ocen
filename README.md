# Dziennik ocen

Projekt na przedmiot **Metody Wirtualizacji**.

Aplikacja webowa do prowadzenia dziennika ocen z wykorzystaniem wirtualizacji i konteneryzacji (Docker + Docker Compose).

## Skład grupy

- Franciszek Wybicki
- Miłosz Wybrański

## Stack technologiczny

| Warstwa       | Technologia                          |
|---------------|--------------------------------------|
| Frontend      | HTML + CSS + JavaScript (nginx)      |
| Backend       | Python + FastAPI                     |
| Baza danych   | PostgreSQL 15 (oficjalny obraz)      |
| Kontenery     | Docker + Docker Compose              |
| Komunikacja   | HTTP + JSON                          |

Frontend łączy się **wyłącznie** z backendem. Backend łączy się z bazą danych.

## Uruchomienie

### Wymagania
- Docker
- Docker Compose

### Start z czystego klonu

```bash
git clone https://github.com/advancedDummy/dziennik-ocen.git
cd dziennik-ocen
docker compose up --build
```

> Opcjonalnie: `cp .env.example .env` i zmień hasła. Compose ma wartości domyślne.

### Aplikacja

- Frontend: [localhost](http://localhost/)
- Backend API: [localhost](http://localhost:3000/)
- Swagger: [localhost/docs](http://localhost:3000/docs)

### Zatrzymanie

```bash
docker compose down
```

### Reset bazy (usuwa volume)

```bash
docker compose down -v
```

## Testy

Testy automatyczne (`pytest`) pokrywają endpointy API, kody błędów `400`/`404` oraz historię zmian.

```bash
# 1. Uruchom stack
docker compose up -d --build

# 2. Poczekaj aż backend będzie healthy, potem:
docker compose exec backend pytest -v
```

## Struktura projektu

```
dziennik-ocen/
├── backend/
│   ├── Dockerfile
│   ├── main.py              # API FastAPI
│   └── requirements.txt
├── frontend/
│   ├── Dockerfile
│   └── index.html           # Interfejs użytkownika
├── db/
│   └── init.sql             # Inicjalizacja tabel + dane przykładowe
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## API – dokumentacja (JSON)

Wszystkie endpointy zwracają i przyjmują dane w formacie JSON.

Base URL: `http://localhost:3000`

Dozwolone wartości ocen: `2.0`, `2.5`, `3.0`, `3.5`, `4.0`, `4.5`, `5.0`.

### Health check

```text
GET /health
```

#### Odpowiedź (200):

```json
{
  "status": "ok",
  "db": "connected"
}
```

### Uczniowie

#### Lista uczniów

```text
GET /api/students
```

#### Odpowiedź (200):

```json
[
  {
    "id": 1,
    "first_name": "Jan",
    "last_name": "Kowalski"
  },
  {
    "id": 2,
    "first_name": "Anna",
    "last_name": "Nowak"
  }
]
```

#### Szczegóły ucznia + jego oceny

```text
GET /api/students/{id}
```

Zwraca dane ucznia oraz listę wszystkich jego ocen (aktywne z `is_deleted: false` na górze listy, a miękko usunięte z `is_deleted: true` na dole, aby umożliwić podgląd ich historii).

#### Odpowiedź (200):

```json
{
  "id": 1,
  "first_name": "Jan",
  "last_name": "Kowalski",
  "grades": [
    {
      "id": 1,
      "student_id": 1,
      "subject": "Matematyka",
      "grade": 4.5,
      "is_deleted": false
    },
    {
      "id": 2,
      "student_id": 1,
      "subject": "Fizyka",
      "grade": 3.0,
      "is_deleted": true
    }
  ]
}
```

#### Błąd (404):

```json
{
  "detail": "Nie znaleziono takiego ucznia"
}
```

---

### Oceny

#### Dodanie oceny

```text
POST /api/grades
Content-Type: application/json
```

#### Body:

```json
{
  "student_id": 1,
  "subject": "Matematyka",
  "grade": 4.5,
  "changed_by": "dr Marek Zieliński"
}
```

Pole `changed_by` jest opcjonalne (domyślnie `"Nauczyciel"`). Zdarzenie zapisywane jest w tabeli `grades_history` z akcją `DODANO`.

#### Odpowiedź (201):

```json
{
  "message": "Dodano ocenę",
  "id": 13
}
```

#### Przykładowe błędy (400):

```json
{
  "detail": "Nieprawidłowa wartość oceny."
}
```

```json
{
  "detail": "Błąd przy dodawaniu oceny, sprawdź czy student istnieje."
}
```

#### Edycja oceny

```text
PUT /api/grades/{id}
Content-Type: application/json
```

#### Body:

```json
{
  "grade": 5.0,
  "changed_by": "dr Marek Zieliński"
}
```

Aktualizuje ocenę i zapisuje w historii wpis `ZMIENIONO` wraz z poprzednią i nową wartością.

#### Odpowiedź (200):

```json
{
  "message": "Zaktualizowano ocenę",
  "id": 1
}
```

#### Przykładowe błędy (404 / 400):

```json
{
  "detail": "Ocena nie istnieje"
}
```

```json
{
  "detail": "Nieprawidłowa wartość oceny."
}
```

#### Usunięcie oceny (miękkie)

```text
DELETE /api/grades/{id}?changed_by=Nauczyciel
```

Ocena nie jest fizycznie kasowana z bazy danych – ustawiana jest flaga `is_deleted = true`, a w tabeli `grades_history` zapisywany jest wpis z akcją `USUNIETO`.

#### Odpowiedź (200):

```json
{
  "message": "Usunito ocenę"
}
```

#### Błąd (404):

```json
{
  "detail": "Ocena nie istnieje"
}
```

#### Historia zmian oceny

```text
GET /api/grades/{id}/history
```

Zwraca chronologiczną listę wszystkich operacji wykonanych na danej ocenie (również dla ocen przeniesionych do archiwum). Możliwe wartości pola `action`: `DODANO`, `ZMIENIONO`, `USUNIETO`.

#### Odpowiedź (200):

```json
{
  "grade_id": 1,
  "subject": "Matematyka",
  "history": [
    {
      "id": 1,
      "grade_id": 1,
      "action": "DODANO",
      "old_grade": null,
      "new_grade": 4.0,
      "changed_by": "dr Marek Zieliński",
      "changed_at": "2026-12-03T10:00:00"
    },
    {
      "id": 2,
      "grade_id": 1,
      "action": "ZMIENIONO",
      "old_grade": 4.0,
      "new_grade": 4.5,
      "changed_by": "dr Marek Zieliński",
      "changed_at": "2026-12-05T14:30:00"
    }
  ]
}
```

#### Błąd (404):

```json
{
  "detail": "Ocena nie istnieje"
}
```

## Frontend

Frontend zawiera dwa główne widoki:
1. **Lista uczniów** – pobierana z `GET /api/students`.
2. **Szczegóły ucznia** – tabela ocen oraz formularz dodawania nowych wpisów.

Funkcje interfejsu:
* dodawanie oceny (`POST /api/grades`) z określeniem autora zmiany (`changed_by`),
* edycja oceny w wierszu (`PUT /api/grades/{id}`),
* miękkie usuwanie oceny (`DELETE /api/grades/{id}?changed_by=...`) – usunięta ocena pozostaje widoczna na dole listy jako wyszarzona i przekreślona z etykietą `usunięta` oraz aktywnym przyciskiem **Historia**,
* podgląd pełnej historii zmian w oknie modalnym (`GET /api/grades/{id}/history`).

Komunikacja z backendem odbywa się wyłącznie za pośrednictwem REST API (`fetch` + JSON).

## Baza danych

Przy pierwszym uruchomieniu kontenera bazy wykonywany jest skrypt `db/init.sql`, który:
- tworzy tabele `students`, `grades` i `grades_history`,
- wstawia przykładowych uczniów i oceny.

Tabela grades ma kolumnę `is_deleted` (miękkie usuwanie).
Tabela `grades_history` przechowuje historię operacji: `DODANO`, `ZMIENIONO`, `USUNIETO`.

Dane są przechowywane w volume Docker (`db_data`), więc przetrwają restart kontenerów.

## Healthcheck i zależności

- `db` – `pg_isready`, backend czeka: `depends_on: condition: service_healthy`
- `backend` – HTTP `/health`, frontend czeka: `depends_on: condition: service_healthy`
- Sieć: jawnie zdefiniowana `app_network`

## Wykorzystanie narzędzi AI

Narzędzia AI zostały wykorzystane w projekcie pomocniczo w następujących obszarach:
- wygenerowanie fikcyjnych danych startowych w pliku `db/init.sql`
- przygotowanie powtarzalnych przypadków testowych dla biblioteki w `backend/test_main.py`
- wsparcie przy strukturze widoku tabeli historii zmian we frontendzie oraz formatowaniu dokumentacji w `README.md`
- konsultacje techniczne dotyczące składni SQL oraz konfiguracji sieciowej kontenerów.