import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app, g

SCHEMA_VERSION = 1

SUBJECTS = (
    ("mathematics", "Mathematics", "Explore patterns, numbers, and problem-solving.", 1),
    ("physics", "Physics", "Understand motion, energy, matter, and the universe.", 2),
    ("chemistry", "Chemistry", "Discover substances, reactions, and the building blocks of matter.", 3),
    ("biology", "Biology", "Study living things, from cells to ecosystems.", 4),
    ("programming", "Programming", "Learn to express ideas through code and computational thinking.", 5),
    ("languages", "Languages", "Build confidence in communication and language learning.", 6),
    ("history", "History", "Explore people, events, and the stories that shaped our world.", 7),
    ("other", "Other", "Explore questions that cross subject boundaries.", 8),
)

LESSONS = (
    (
        "mathematics",
        "patterns-and-variables",
        "Patterns and variables",
        "An introduction to using variables to describe number patterns.",
        "A variable is a symbol, often a letter, that stands for a number. "
        "In the pattern 3, 6, 9, 12, each term is three times its position. "
        "We can describe that rule with the expression 3n, where n is the term's position. "
        "For example, when n = 5, 3n = 15. To check a pattern rule, substitute several "
        "term positions and compare the results with the sequence.",
        "beginner",
        10,
    ),
    (
        "physics",
        "describing-motion",
        "Describing motion",
        "Use distance and time to describe how quickly an object moves.",
        "Speed describes the distance an object travels in a given time. "
        "For steady motion, speed = distance / time. If a cyclist travels 120 metres "
        "in 20 seconds, the speed is 120 / 20 = 6 metres per second. Always check that "
        "the units match: metres divided by seconds gives metres per second. "
        "A change in velocity, including a change in direction, is acceleration.",
        "beginner",
        10,
    ),
    (
        "chemistry",
        "atoms-and-elements",
        "Atoms and elements",
        "Learn how atoms and elements describe the building blocks of matter.",
        "An atom is a basic unit of an element. It has a nucleus containing protons "
        "and usually neutrons, with electrons around the nucleus. An element is made "
        "of atoms with the same number of protons. For example, every carbon atom has "
        "six protons. Atoms can join through chemical bonds to form molecules, while "
        "a chemical reaction rearranges atoms rather than creating or destroying them.",
        "beginner",
        12,
    ),
    (
        "biology",
        "cells-and-life",
        "Cells and life",
        "Explore the cell as a fundamental unit of living things.",
        "Cells are the smallest units that carry out the processes of life. "
        "Many cells have a membrane that controls what enters and leaves, cytoplasm "
        "where many reactions happen, and genetic material that carries instructions. "
        "Plant cells also have structures such as a cell wall and chloroplasts. "
        "Cells work together in tissues, tissues in organs, and organs in systems.",
        "beginner",
        12,
    ),
    (
        "programming",
        "variables-and-values",
        "Variables and values",
        "Store and reuse information with variables.",
        "A variable gives a name to a value so a program can use it later. "
        "For example, in Python, score = 3 stores the number 3 under the name score. "
        "The expression score + 2 evaluates to 5 without changing score; "
        "score = score + 2 assigns the new value 5 back to score. Clear names make "
        "a program easier for people to understand.",
        "beginner",
        10,
    ),
    (
        "languages",
        "learning-new-words",
        "Learning new words in context",
        "Use context and repetition to make new vocabulary easier to remember.",
        "When you meet an unfamiliar word, first use the surrounding sentence to "
        "make a careful guess about its meaning. Check the word in a trusted dictionary, "
        "then write a short example of your own. Review the word after a delay and "
        "try to recall it before looking at your notes. Spaced retrieval helps you "
        "notice what you remember and what needs another look.",
        "beginner",
        8,
    ),
    (
        "history",
        "reading-historical-sources",
        "Reading historical sources",
        "Ask who created a source, when, and for what purpose.",
        "A historical source is evidence from or about the past. Before relying on it, "
        "ask who created it, when it was made, and what the creator may have wanted "
        "its audience to think or do. Compare it with other sources: agreement can "
        "strengthen a claim, while disagreement may reveal different perspectives. "
        "Separate what a source directly shows from what you infer from it.",
        "beginner",
        10,
    ),
    (
        "other",
        "asking-better-questions",
        "Asking better questions",
        "Turn a broad curiosity into a question you can investigate.",
        "A useful learning question is specific enough to explore but open enough to "
        "invite reasoning. Start with what you already know, identify what is unclear, "
        "and ask what evidence could help. For example, replace 'How does nature work?' "
        "with 'How does the amount of light affect the direction a young plant grows?' "
        "A clear question helps you choose a next step and evaluate what you discover.",
        "beginner",
        8,
    ),
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_profiles (
    student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
    display_name TEXT NOT NULL,
    learning_level TEXT NOT NULL DEFAULT 'beginner'
        CHECK (learning_level IN ('beginner', 'intermediate', 'advanced')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subjects (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    sort_order INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_slug TEXT NOT NULL REFERENCES subjects(slug) ON DELETE RESTRICT,
    slug TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    content TEXT NOT NULL,
    difficulty TEXT NOT NULL
        CHECK (difficulty IN ('beginner', 'intermediate', 'advanced')),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    order_index INTEGER NOT NULL DEFAULT 0,
    is_published INTEGER NOT NULL DEFAULT 1 CHECK (is_published IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (subject_slug, slug)
);

CREATE TABLE IF NOT EXISTS learning_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'completed' CHECK (status IN ('completed')),
    completed_at TEXT NOT NULL,
    UNIQUE (student_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
    total_questions INTEGER NOT NULL CHECK (total_questions > 0),
    correct_answers INTEGER NOT NULL
        CHECK (correct_answers >= 0 AND correct_answers <= total_questions),
    answers_json TEXT NOT NULL,
    completed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_learning_preferences (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_slug TEXT NOT NULL REFERENCES subjects(slug) ON DELETE CASCADE,
    preference_score REAL NOT NULL DEFAULT 0
        CHECK (preference_score >= 0 AND preference_score <= 100),
    learning_level TEXT NOT NULL DEFAULT 'beginner'
        CHECK (learning_level IN ('beginner', 'intermediate', 'advanced')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (student_id, subject_slug)
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    id TEXT PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_slug TEXT REFERENCES subjects(slug) ON DELETE SET NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_conversation_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL
        REFERENCES ai_conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rate_limit_buckets (
    bucket_key TEXT PRIMARY KEY,
    window_start INTEGER NOT NULL,
    request_count INTEGER NOT NULL CHECK (request_count > 0)
);

CREATE INDEX IF NOT EXISTS idx_lessons_subject_order
    ON lessons(subject_slug, is_published, order_index);
CREATE INDEX IF NOT EXISTS idx_progress_student_completed
    ON learning_progress(student_id, completed_at DESC);
CREATE INDEX IF NOT EXISTS idx_quiz_student_completed
    ON quiz_attempts(student_id, completed_at DESC);
CREATE INDEX IF NOT EXISTS idx_conversations_student_updated
    ON ai_conversations(student_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
    ON ai_conversation_messages(conversation_id, created_at);
"""


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect(database_path):
    if database_path != ":memory:":
        Path(database_path).expanduser().resolve().parent.mkdir(
            parents=True, exist_ok=True
        )
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def initialize_database(database_path):
    connection = _connect(database_path)
    try:
        connection.executescript(SCHEMA)
        now = utc_now()
        connection.executemany(
            """
            INSERT OR IGNORE INTO subjects (slug, name, description, sort_order)
            VALUES (?, ?, ?, ?)
            """,
            SUBJECTS,
        )
        for index, lesson in enumerate(LESSONS, start=1):
            (
                subject_slug,
                slug,
                title,
                summary,
                content,
                difficulty,
                duration_minutes,
            ) = lesson
            connection.execute(
                """
                INSERT OR IGNORE INTO lessons (
                    subject_slug, slug, title, summary, content, difficulty,
                    duration_minutes, order_index, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    subject_slug,
                    slug,
                    title,
                    summary,
                    content,
                    difficulty,
                    duration_minutes,
                    index,
                    now,
                    now,
                ),
            )
        connection.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
            (SCHEMA_VERSION, now),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_app(app):
    initialize_database(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)


def get_db():
    if "database" not in g:
        g.database = _connect(current_app.config["DATABASE_PATH"])
    return g.database


def close_db(_error=None):
    connection = g.pop("database", None)
    if connection is not None:
        connection.close()


@contextmanager
def transaction(connection=None):
    connection = connection or get_db()
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()
