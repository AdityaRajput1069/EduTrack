import sqlite3
import os


# =========================================
# DATABASE LOCATION
# =========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(
    BASE_DIR,
    "edutrack.db"
)


# =========================================
# DATABASE CONNECTION
# =========================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    # Enable foreign-key support
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# =========================================
# CREATE DATABASE
# =========================================

def create_database():

    connection = get_db_connection()

    cursor = connection.cursor()


    # =========================================
    # CLASSES TABLE
    # =========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS classes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            class_name TEXT NOT NULL UNIQUE

        )
    """)


    # =========================================
    # SECTIONS TABLE
    # =========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sections (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            class_id INTEGER NOT NULL,

            section_name TEXT NOT NULL,

            UNIQUE(class_id, section_name),

            FOREIGN KEY(class_id)
                REFERENCES classes(id)
                ON DELETE CASCADE

        )
    """)


    # =========================================
    # STUDENTS TABLE
    # =========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            roll_number TEXT NOT NULL UNIQUE,

            class_name TEXT NOT NULL,

            email TEXT,

            section_id INTEGER,

            FOREIGN KEY(section_id)
                REFERENCES sections(id)
                ON DELETE SET NULL

        )
    """)


    # =========================================
    # ATTENDANCE TABLE
    # =========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            student_id INTEGER NOT NULL,

            date TEXT NOT NULL,

            status TEXT NOT NULL
                CHECK(status IN ('Present', 'Absent')),

            UNIQUE(student_id, date),

            FOREIGN KEY(student_id)
                REFERENCES students(id)
                ON DELETE CASCADE

        )
    """)


    # =========================================
    # DEFAULT CLASSES
    # =========================================

    default_classes = [
        "9",
        "10",
        "11",
        "12"
    ]

    for class_name in default_classes:

        cursor.execute(
            """
            INSERT OR IGNORE INTO classes (class_name)
            VALUES (?)
            """,
            (class_name,)
        )


    # =========================================
    # DEFAULT SECTIONS
    # =========================================

    class_rows = cursor.execute(
        """
        SELECT id, class_name
        FROM classes
        ORDER BY CAST(class_name AS INTEGER)
        """
    ).fetchall()


    for class_row in class_rows:

        for section_name in ["A", "B", "C"]:

            cursor.execute(
                """
                INSERT OR IGNORE INTO sections
                (
                    class_id,
                    section_name
                )
                VALUES (?, ?)
                """,
                (
                    class_row["id"],
                    section_name
                )
            )


    # =========================================
    # DATABASE UPDATE / MIGRATION
    # =========================================

    # Check whether the existing students table
    # already has section_id.

    student_columns = cursor.execute(
        """
        PRAGMA table_info(students)
        """
    ).fetchall()


    column_names = [
        column["name"]
        for column in student_columns
    ]


    if "section_id" not in column_names:

        cursor.execute(
            """
            ALTER TABLE students
            ADD COLUMN section_id INTEGER
            """
        )


    connection.commit()

    connection.close()