CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS grades (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(50) NOT NULL,
    grade NUMERIC(3, 1) NOT NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS grades_history (
    id SERIAL PRIMARY KEY,
    grade_id INTEGER NOT NULL REFERENCES grades(id),
    action VARCHAR(20) NOT NULL,          -- 'DODANO', 'ZMIENIONO', 'USUNIETO'
    old_grade NUMERIC(3, 1),
    new_grade NUMERIC(3, 1),
    changed_by VARCHAR(100) NOT NULL,
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 1. Uczniowie (ID od 1 do 6)
INSERT INTO students (first_name, last_name) VALUES 
('Jan', 'Kowalski'),
('Anna', 'Nowak'),
('Piotr', 'Wiśniewski'),
('Maria', 'Wójcik'),
('Tomasz', 'Kamiński'),
('Katarzyna', 'Lewandowska');

-- 2. Oceny startowe (ID od 1 do 12)
INSERT INTO grades (student_id, subject, grade) VALUES 
(1, 'Matematyka', 4.5),       -- ID 1 (poprawa z 4.0 na 4.5)
(1, 'Fizyka', 3.0),           -- ID 2
(1, 'Informatyka', 5.0),      -- ID 3
(2, 'Biologia', 5.0),         -- ID 4
(2, 'Chemia', 4.5),           -- ID 5
(3, 'Matematyka', 3.5),       -- ID 6
(3, 'Historia', 4.0),         -- ID 7
(4, 'Język angielski', 5.0),  -- ID 8
(4, 'Informatyka', 4.5),      -- ID 9
(5, 'Fizyka', 2.0),           -- ID 10
(5, 'Matematyka', 3.0),       -- ID 11
(6, 'Biologia', 4.0);         -- ID 12

-- 3. Historia zmian dla ocen startowych
INSERT INTO grades_history (grade_id, action, old_grade, new_grade, changed_by, changed_at) VALUES 
(1, 'DODANO', NULL, 4.0, 'dr Marek Zieliński', CURRENT_TIMESTAMP - INTERVAL '3 days'),
(1, 'ZMIENIONO', 4.0, 4.5, 'dr Marek Zieliński', CURRENT_TIMESTAMP - INTERVAL '1 day'),
(2, 'DODANO', NULL, 3.0, 'mgr Ewa Kaczmarek', CURRENT_TIMESTAMP - INTERVAL '2 days'),
(3, 'DODANO', NULL, 5.0, 'inż. Adam Szymański', CURRENT_TIMESTAMP - INTERVAL '2 days'),
(4, 'DODANO', NULL, 5.0, 'mgr Beata Dąbrowska', CURRENT_TIMESTAMP - INTERVAL '4 days'),
(5, 'DODANO', NULL, 4.5, 'dr hab. Piotr Mazur', CURRENT_TIMESTAMP - INTERVAL '3 days'),
(6, 'DODANO', NULL, 3.5, 'dr Marek Zieliński', CURRENT_TIMESTAMP - INTERVAL '5 days'),
(7, 'DODANO', NULL, 4.0, 'mgr Karol Woźniak', CURRENT_TIMESTAMP - INTERVAL '2 days'),
(8, 'DODANO', NULL, 5.0, 'mgr Anna Grabowska', CURRENT_TIMESTAMP - INTERVAL '1 day'),
(9, 'DODANO', NULL, 4.5, 'inż. Adam Szymański', CURRENT_TIMESTAMP - INTERVAL '1 day'),
(10, 'DODANO', NULL, 2.0, 'mgr Ewa Kaczmarek', CURRENT_TIMESTAMP - INTERVAL '6 days'),
(11, 'DODANO', NULL, 3.0, 'dr Marek Zieliński', CURRENT_TIMESTAMP - INTERVAL '2 days'),
(12, 'DODANO', NULL, 4.0, 'mgr Beata Dąbrowska', CURRENT_TIMESTAMP - INTERVAL '1 day');