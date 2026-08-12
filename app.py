from flask import Flask, render_template, request, redirect
from database import get_db_connection, create_database
from datetime import date


app = Flask(__name__)


# =========================================
# CREATE DATABASE
# =========================================

create_database()


# =========================================
# HELPER
# GET CLASSES WITH SECTIONS
# =========================================

def get_classes_with_sections(connection):

    classes = connection.execute(
        """
        SELECT *
        FROM classes
        ORDER BY CAST(class_name AS INTEGER)
        """
    ).fetchall()


    result = []


    for class_row in classes:

        sections = connection.execute(
            """
            SELECT *
            FROM sections
            WHERE class_id = ?
            ORDER BY section_name
            """,
            (class_row["id"],)
        ).fetchall()


        result.append({

            "id": class_row["id"],

            "class_name": class_row["class_name"],

            "sections": sections

        })


    return result


# =========================================
# DASHBOARD
# =========================================

@app.route("/")
def home():

    connection = get_db_connection()


    students = connection.execute(
        """
        SELECT *
        FROM students
        ORDER BY name
        """
    ).fetchall()


    today = date.today().isoformat()


    present_today = connection.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        AND status = 'Present'
        """,
        (today,)
    ).fetchone()[0]


    absent_today = connection.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        AND status = 'Absent'
        """,
        (today,)
    ).fetchone()[0]


    total_students = len(students)


    if total_students > 0:

        attendance_percentage = round(
            (present_today / total_students) * 100,
            1
        )

    else:

        attendance_percentage = 0


    connection.close()


    return render_template(
        "index.html",

        students=students,

        total_students=total_students,

        present_today=present_today,

        absent_today=absent_today,

        attendance_percentage=attendance_percentage
    )


# =========================================
# STUDENTS PAGE
# =========================================

@app.route("/student")
def student():

    connection = get_db_connection()


    students = connection.execute(
        """
        SELECT

            students.*,

            classes.class_name AS class_label,

            sections.section_name AS section_label

        FROM students

        LEFT JOIN sections
            ON students.section_id = sections.id

        LEFT JOIN classes
            ON sections.class_id = classes.id

        ORDER BY students.name
        """
    ).fetchall()


    classes = get_classes_with_sections(
        connection
    )


    connection.close()


    return render_template(
        "student.html",

        students=students,

        classes=classes
    )


# =========================================
# ADD STUDENT
# =========================================

@app.route(
    "/add-student",
    methods=["POST"]
)
def add_student():

    name = request.form.get(
        "name",
        ""
    ).strip()


    roll_number = request.form.get(
        "roll_number",
        ""
    ).strip()


    email = request.form.get(
        "email",
        ""
    ).strip()


    section_id = request.form.get(
        "section_id",
        ""
    ).strip()


    if not name or not roll_number or not section_id:

        return (
            "Please fill in Name, Roll Number and Section.",
            400
        )


    connection = get_db_connection()


    existing_student = connection.execute(
        """
        SELECT id
        FROM students
        WHERE roll_number = ?
        """,
        (roll_number,)
    ).fetchone()


    if existing_student:

        connection.close()

        return (
            "A student with this roll number already exists.",
            400
        )


    section_row = connection.execute(
        """
        SELECT

            sections.section_name,

            classes.class_name

        FROM sections

        LEFT JOIN classes
            ON sections.class_id = classes.id

        WHERE sections.id = ?
        """,
        (section_id,)
    ).fetchone()


    if section_row is None:

        connection.close()

        return (
            "Invalid class/section selected.",
            400
        )


    class_name = (
        f'{section_row["class_name"]}-'
        f'{section_row["section_name"]}'
    )


    try:

        connection.execute(
            """
            INSERT INTO students
            (
                name,
                roll_number,
                class_name,
                email,
                section_id
            )

            VALUES (?, ?, ?, ?, ?)
            """,

            (
                name,
                roll_number,
                class_name,
                email,
                section_id
            )
        )


        connection.commit()


    except Exception as error:

        connection.rollback()

        connection.close()

        return (
            f"Could not add student: {error}",
            400
        )


    connection.close()


    return redirect("/student")


# =========================================
# EDIT STUDENT
# =========================================

@app.route("/edit-student/<int:student_id>")
def edit_student(student_id):

    connection = get_db_connection()

    student = connection.execute(
        """
        SELECT
            students.*,
            sections.class_id
        FROM students
        LEFT JOIN sections
            ON students.section_id = sections.id
        WHERE students.id = ?
        """,
        (student_id,)
    ).fetchone()

    classes = get_classes_with_sections(connection)

    connection.close()

    if student is None:
        return "Student not found", 404

    return render_template(
        "edit_student.html",
        student=student,
        classes=classes
    )

def edit_student(student_id):

    connection = get_db_connection()


    student = connection.execute(
        """
        SELECT *
        FROM students
        WHERE id = ?
        """,
        (student_id,)
    ).fetchone()


    classes = get_classes_with_sections(
        connection
    )


    connection.close()


    if student is None:

        return "Student not found", 404


    return render_template(
        "edit_student.html",

        student=student,

        classes=classes
    )


# =========================================
# UPDATE STUDENT
# =========================================

@app.route(
    "/update-student/<int:student_id>",
    methods=["POST"]
)
def update_student(student_id):

    name = request.form.get(
        "name",
        ""
    ).strip()


    roll_number = request.form.get(
        "roll_number",
        ""
    ).strip()


    email = request.form.get(
        "email",
        ""
    ).strip()


    section_id = request.form.get(
        "section_id",
        ""
    ).strip()


    if not name or not roll_number or not section_id:

        return (
            "Please fill in all required fields.",
            400
        )


    connection = get_db_connection()


    existing_student = connection.execute(
        """
        SELECT id
        FROM students
        WHERE roll_number = ?
        AND id != ?
        """,
        (
            roll_number,
            student_id
        )
    ).fetchone()


    if existing_student:

        connection.close()

        return (
            "Another student already uses this roll number.",
            400
        )


    section_row = connection.execute(
        """
        SELECT

            sections.section_name,

            classes.class_name

        FROM sections

        LEFT JOIN classes
            ON sections.class_id = classes.id

        WHERE sections.id = ?
        """,
        (section_id,)
    ).fetchone()


    if section_row is None:

        connection.close()

        return (
            "Invalid class/section selected.",
            400
        )


    class_name = (
        f'{section_row["class_name"]}-'
        f'{section_row["section_name"]}'
    )


    try:

        connection.execute(
            """
            UPDATE students

            SET

                name = ?,

                roll_number = ?,

                class_name = ?,

                email = ?,

                section_id = ?

            WHERE id = ?
            """,

            (
                name,
                roll_number,
                class_name,
                email,
                section_id,
                student_id
            )
        )


        connection.commit()


    except Exception as error:

        connection.rollback()

        connection.close()

        return (
            f"Could not update student: {error}",
            400
        )


    connection.close()


    return redirect("/student")


# =========================================
# DELETE STUDENT
# =========================================

@app.route(
    "/delete-student/<int:student_id>"
)
def delete_student(student_id):

    connection = get_db_connection()


    connection.execute(
        """
        DELETE FROM attendance
        WHERE student_id = ?
        """,
        (student_id,)
    )


    connection.execute(
        """
        DELETE FROM students
        WHERE id = ?
        """,
        (student_id,)
    )


    connection.commit()

    connection.close()


    return redirect("/student")


# =========================================
# ATTENDANCE PAGE
# =========================================

@app.route("/attendance")
def attendance():

    connection = get_db_connection()


    class_id = request.args.get(
        "class_id",
        ""
    ).strip()


    section_id = request.args.get(
        "section_id",
        ""
    ).strip()


    query = """
        SELECT

            students.*,

            sections.class_id AS section_class_id,

            sections.section_name,

            classes.class_name AS class_label

        FROM students

        LEFT JOIN sections
            ON students.section_id = sections.id

        LEFT JOIN classes
            ON sections.class_id = classes.id

        WHERE 1 = 1
    """


    params = []


    if section_id:

        query += """
            AND students.section_id = ?
        """

        params.append(section_id)


    elif class_id:

        query += """
            AND sections.class_id = ?
        """

        params.append(class_id)


    query += """
        ORDER BY students.name
    """


    students = connection.execute(
        query,
        params
    ).fetchall()


    today = date.today().isoformat()


    attendance_records = connection.execute(
        """
        SELECT

            student_id,

            status

        FROM attendance

        WHERE date = ?
        """,
        (today,)
    ).fetchall()


    classes = get_classes_with_sections(
        connection
    )


    connection.close()


    attendance_map = {

        record["student_id"]:
            record["status"]

        for record in attendance_records

    }


    return render_template(

        "attendance.html",

        students=students,

        attendance_map=attendance_map,

        today=today,

        classes=classes,

        selected_class_id=class_id,

        selected_section_id=section_id

    )


# =========================================
# SAVE ATTENDANCE
# =========================================

@app.route(
    "/save-attendance",
    methods=["POST"]
)
def save_attendance():

    attendance_date = request.form.get(
        "date",
        date.today().isoformat()
    )


    connection = get_db_connection()


    students = connection.execute(
        """
        SELECT id
        FROM students
        """
    ).fetchall()


    try:

        for student in students:

            student_id = student["id"]


            status = request.form.get(
                f"status_{student_id}"
            )


            if status not in [
                "Present",
                "Absent"
            ]:

                continue


            connection.execute(
                """
                INSERT INTO attendance
                (
                    student_id,
                    date,
                    status
                )

                VALUES (?, ?, ?)

                ON CONFLICT(student_id, date)

                DO UPDATE SET
                    status = excluded.status
                """,

                (
                    student_id,
                    attendance_date,
                    status
                )
            )


        connection.commit()


    except Exception as error:

        connection.rollback()

        connection.close()

        return (
            f"Could not save attendance: {error}",
            400
        )


    connection.close()


    return redirect("/attendance")


# =========================================
# ATTENDANCE RESULTS
# =========================================

@app.route(
    "/attendance-results"
)
def attendance_results():

    connection = get_db_connection()


    students = connection.execute(
        """
        SELECT

            students.*,

            classes.class_name AS class_label,

            sections.section_name AS section_label

        FROM students

        LEFT JOIN sections
            ON students.section_id = sections.id

        LEFT JOIN classes
            ON sections.class_id = classes.id

        ORDER BY students.name
        """
    ).fetchall()


    results = []


    for student in students:


        total_days = connection.execute(
            """
            SELECT COUNT(*)

            FROM attendance

            WHERE student_id = ?
            """,
            (student["id"],)
        ).fetchone()[0]


        present_days = connection.execute(
            """
            SELECT COUNT(*)

            FROM attendance

            WHERE student_id = ?

            AND status = 'Present'
            """,
            (student["id"],)
        ).fetchone()[0]


        absent_days = connection.execute(
            """
            SELECT COUNT(*)

            FROM attendance

            WHERE student_id = ?

            AND status = 'Absent'
            """,
            (student["id"],)
        ).fetchone()[0]


        if total_days > 0:

            attendance_rate = round(

                (
                    present_days
                    /
                    total_days
                )
                * 100,

                1

            )

        else:

            attendance_rate = 0


        if (
            student["class_label"]
            and
            student["section_label"]
        ):

            display_class = (
                f'{student["class_label"]}-'
                f'{student["section_label"]}'
            )

        else:

            display_class = student["class_name"]


        results.append({

            "id":
                student["id"],

            "name":
                student["name"],

            "roll_number":
                student["roll_number"],

            "class_name":
                display_class,

            "total_days":
                total_days,

            "present_days":
                present_days,

            "absent_days":
                absent_days,

            "attendance_rate":
                attendance_rate

        })


    connection.close()


    return render_template(
        "attendance_results.html",
        results=results
    )


# =========================================
# RUN APPLICATION
# =========================================

if __name__ == "__main__":

    app.run(
        debug=True
    )