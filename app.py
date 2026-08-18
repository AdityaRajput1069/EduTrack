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


    # -----------------------------------------
    # CURRENT DATE
    # -----------------------------------------

    today = date.today()

    today_iso = today.isoformat()

    display_date = today.strftime("%d %B %Y")

    day_name = today.strftime("%A")


    # -----------------------------------------
    # TOTAL STUDENTS
    # -----------------------------------------

    total_students = connection.execute(
        """
        SELECT COUNT(*)
        FROM students
        """
    ).fetchone()[0]


    # -----------------------------------------
    # PRESENT TODAY
    # -----------------------------------------

    present_today = connection.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        AND status = 'Present'
        """,
        (today_iso,)
    ).fetchone()[0]


    # -----------------------------------------
    # ABSENT TODAY
    # -----------------------------------------

    absent_today = connection.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        AND status = 'Absent'
        """,
        (today_iso,)
    ).fetchone()[0]


    # -----------------------------------------
    # MARKED TODAY
    # -----------------------------------------

    marked_today = connection.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        """,
        (today_iso,)
    ).fetchone()[0]


    # -----------------------------------------
    # TODAY'S ATTENDANCE PERCENTAGE
    #
    # Only students whose attendance has actually
    # been marked are included.
    # -----------------------------------------

    if marked_today > 0:

        attendance_percentage = round(
            (present_today / marked_today) * 100,
            1
        )

    else:

        attendance_percentage = 0


    # -----------------------------------------
    # CLASS / SECTION ATTENDANCE OVERVIEW
    # -----------------------------------------

    class_rows = connection.execute(
        """
        SELECT

            classes.class_name AS class_name,

            sections.section_name AS section_name,

            COUNT(students.id) AS total_students,

            COUNT(
                CASE
                    WHEN attendance.status = 'Present'
                    THEN 1
                END
            ) AS present_students,

            COUNT(
                CASE
                    WHEN attendance.status = 'Absent'
                    THEN 1
                END
            ) AS absent_students

        FROM sections

        LEFT JOIN classes
            ON sections.class_id = classes.id

        LEFT JOIN students
            ON students.section_id = sections.id

        LEFT JOIN attendance
            ON attendance.student_id = students.id
            AND attendance.date = ?

        GROUP BY
            classes.id,
            sections.id

        ORDER BY
            CAST(classes.class_name AS INTEGER),
            sections.section_name
        """,
        (today_iso,)
    ).fetchall()


    class_attendance = []


    for row in class_rows:

        total = row["total_students"] or 0

        present = row["present_students"] or 0

        absent = row["absent_students"] or 0


        if total > 0:

            percentage = round(
                (present / total) * 100
            )

        else:

            percentage = 0


        class_attendance.append({

            "class_name":
                f'{row["class_name"]}-{row["section_name"]}',

            "total_students":
                total,

            "present_students":
                present,

            "absent_students":
                absent,

            "percentage":
                percentage

        })


    # -----------------------------------------
    # LOW ATTENDANCE STUDENTS
    # -----------------------------------------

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


    low_attendance_students = []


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


        # Students with no attendance history
        # should not appear as low-attendance students.

        if total_days == 0:
            continue


        attendance_rate = round(
            (present_days / total_days) * 100,
            1
        )


        if attendance_rate < 75:

            if attendance_rate < 60:
                status = "Low"
                status_class = "danger"

            else:
                status = "Watch"
                status_class = "warning"


            if (
                student["class_label"]
                and student["section_label"]
            ):

                display_class = (
                    f'{student["class_label"]}-'
                    f'{student["section_label"]}'
                )

            else:

                display_class = student["class_name"]


            # Create initials

            name_parts = student["name"].split()

            if len(name_parts) >= 2:

                initials = (
                    name_parts[0][0]
                    +
                    name_parts[-1][0]
                ).upper()

            else:

                initials = student["name"][:2].upper()


            low_attendance_students.append({

                "id":
                    student["id"],

                "name":
                    student["name"],

                "roll_number":
                    student["roll_number"],

                "class_name":
                    display_class,

                "attendance_rate":
                    attendance_rate,

                "status":
                    status,

                "status_class":
                    status_class,

                "initials":
                    initials

            })


    # Sort lowest attendance first

    low_attendance_students.sort(
        key=lambda student:
            student["attendance_rate"]
    )


    # Only show the first few on dashboard

    low_attendance_students = \
        low_attendance_students[:5]


    # -----------------------------------------
    # CLOSE DATABASE
    # -----------------------------------------

    connection.close()


    # -----------------------------------------
    # SEND DATA TO DASHBOARD
    # -----------------------------------------

    return render_template(

        "index.html",

        total_students=total_students,

        present_today=present_today,

        absent_today=absent_today,

        marked_today=marked_today,

        attendance_percentage=attendance_percentage,

        display_date=display_date,

        day_name=day_name,

        class_attendance=class_attendance,

        low_attendance_students=
            low_attendance_students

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

    