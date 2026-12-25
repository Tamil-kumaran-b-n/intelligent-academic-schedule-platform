import sqlite3

from database.database import get_connection


# =========================================================
# SEMESTER NORMALIZATION
# =========================================================

def normalize_semester(value):
    """
    Normalize common semester formats to an integer.

    Examples:
        1
        "1"
        "I Semester"
        "Semester 1"
        "IV"
        "IV Semester"
    """
    if value is None:
        return None

    raw = str(value).strip()

    if not raw:
        return None

    import re

    numeric = re.search(r"\b(\d{1,2})\b", raw)

    if numeric:
        return int(numeric.group(1))

    roman = re.search(
        r"\b(I|II|III|IV|V|VI|VII|VIII|IX|X)\b",
        raw.upper()
    )

    if roman:
        roman_map = {
            "I": 1,
            "II": 2,
            "III": 3,
            "IV": 4,
            "V": 5,
            "VI": 6,
            "VII": 7,
            "VIII": 8,
            "IX": 9,
            "X": 10
        }

        return roman_map.get(roman.group(1))

    return None


# =========================================================
# CREATE / MIGRATE WORKLOAD TABLE
# =========================================================

def create_workload_table():
    conn = get_connection()

    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS faculty_workload
            (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                faculty_id INTEGER NOT NULL,

                class_id INTEGER NOT NULL,

                subject_id INTEGER NOT NULL,

                priority TEXT NOT NULL
                    DEFAULT 'Normal',

                periods_per_week INTEGER NOT NULL,

                semester TEXT,

                class2_id INTEGER,
                class3_id INTEGER,
                class4_id INTEGER,

                UNIQUE (
                    faculty_id,
                    class_id,
                    subject_id
                ),

                FOREIGN KEY (faculty_id)
                    REFERENCES faculty(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (class_id)
                    REFERENCES classes(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (subject_id)
                    REFERENCES subjects(id)
                    ON DELETE CASCADE
            )
            """
        )

        # -------------------------------------------------
        # Migration for existing databases.
        # -------------------------------------------------

        columns = conn.execute(
            "PRAGMA table_info(faculty_workload)"
        ).fetchall()

        column_names = {
            column[1]
            for column in columns
        }

        if "semester" not in column_names:
            conn.execute(
                """
                ALTER TABLE faculty_workload
                ADD COLUMN semester TEXT
                """
            )

        if "software_added_periods" not in column_names:
            conn.execute(
                """
                ALTER TABLE faculty_workload
                ADD COLUMN software_added_periods INTEGER NOT NULL DEFAULT 0
                """
            )

        if "class2_id" not in column_names:
            conn.execute(
                """
                ALTER TABLE faculty_workload
                ADD COLUMN class2_id INTEGER
                """
            )

        for optional_class_column in ("class3_id", "class4_id"):
            if optional_class_column not in column_names:
                conn.execute(
                    f"ALTER TABLE faculty_workload ADD COLUMN {optional_class_column} INTEGER"
                )

        # -------------------------------------------------
        # Repair existing workload rows.
        #
        # If an old workload has no stored semester,
        # derive it from its subject.
        # -------------------------------------------------

        conn.execute(
            """
            UPDATE faculty_workload
            SET semester = (
                SELECT s.semester
                FROM subjects s
                WHERE s.id = faculty_workload.subject_id
            )
            WHERE semester IS NULL
               OR TRIM(semester) = ''
            """
        )

        conn.commit()

    finally:
        conn.close()


# =========================================================
# ADD WORKLOAD
# =========================================================

def add_workload(
    faculty_id,
    class_id,
    subject_id,
    priority,
    periods_per_week,
    semester=None,
    class2_id=None,
    class3_id=None,
    class4_id=None
):
    create_workload_table()

    conn = get_connection()

    try:
        # If semester was not supplied, derive it from the subject.
        if semester is None:
            row = conn.execute(
                """
                SELECT semester
                FROM subjects
                WHERE id = ?
                LIMIT 1
                """,
                (subject_id,)
            ).fetchone()

            semester = row[0] if row else None

        normalized = normalize_semester(semester)

        if normalized is not None:
            semester = str(normalized)

        cursor = conn.execute(
            """
            INSERT INTO faculty_workload
            (
                faculty_id,
                class_id,
                subject_id,
                priority,
                periods_per_week,
                semester,
                software_added_periods,
                class2_id,
                class3_id,
                class4_id
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
            """,
            (
                faculty_id,
                class_id,
                subject_id,
                priority,
                periods_per_week,
                semester,
                class2_id,
                class3_id,
                class4_id
            )
        )

        conn.commit()

        return cursor.lastrowid

    except sqlite3.IntegrityError:
        return None

    finally:
        conn.close()


# =========================================================
# GET ALL WORKLOADS
# =========================================================

def get_all_workloads():
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT

                fw.id,

                f.id,
                f.faculty_id,
                f.name,

                c.id,
                c.class_name,
                c.department,
                c.semester,
                c.academic_year,

                s.id,
                s.subject_code,
                s.subject_name,

                fw.priority,
                fw.periods_per_week,

                fw.semester,

                COALESCE(fw.software_added_periods, 0),

                fw.class2_id,
                c2.class_name,
                fw.class3_id,
                c3.class_name,
                fw.class4_id,
                c4.class_name

            FROM faculty_workload fw

            INNER JOIN faculty f
                ON fw.faculty_id = f.id

            INNER JOIN classes c
                ON fw.class_id = c.id

            LEFT JOIN classes c2
                ON fw.class2_id = c2.id

            LEFT JOIN classes c3
                ON fw.class3_id = c3.id

            LEFT JOIN classes c4
                ON fw.class4_id = c4.id

            INNER JOIN subjects s
                ON fw.subject_id = s.id

            ORDER BY
                f.name,
                c.class_name,
                CAST(
                    COALESCE(
                        fw.semester,
                        s.semester,
                        c.semester
                    ) AS INTEGER
                ),
                s.subject_code
            """
        )

        return cursor.fetchall()

    finally:
        conn.close()


# =========================================================
# GET SINGLE WORKLOAD
# =========================================================

def get_workload_by_id(workload_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT

                fw.id,

                f.id,
                f.faculty_id,
                f.name,

                c.id,
                c.class_name,
                c.department,
                c.semester,
                c.academic_year,

                s.id,
                s.subject_code,
                s.subject_name,

                fw.priority,
                fw.periods_per_week,

                fw.semester,

                COALESCE(fw.software_added_periods, 0),

                fw.class2_id,
                c2.class_name,
                fw.class3_id,
                c3.class_name,
                fw.class4_id,
                c4.class_name

            FROM faculty_workload fw

            INNER JOIN faculty f
                ON fw.faculty_id = f.id

            INNER JOIN classes c
                ON fw.class_id = c.id

            LEFT JOIN classes c2
                ON fw.class2_id = c2.id

            LEFT JOIN classes c3
                ON fw.class3_id = c3.id

            LEFT JOIN classes c4
                ON fw.class4_id = c4.id

            INNER JOIN subjects s
                ON fw.subject_id = s.id

            WHERE fw.id = ?

            LIMIT 1
            """,
            (workload_id,)
        )

        return cursor.fetchone()

    finally:
        conn.close()


# =========================================================
# GET WORKLOADS BY FACULTY
# =========================================================

def get_workloads_by_faculty(faculty_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT

                fw.id,

                f.name,

                c.class_name,
                c.department,
                c.semester,

                s.subject_code,
                s.subject_name,

                fw.priority,
                fw.periods_per_week,

                fw.semester,

                COALESCE(fw.software_added_periods, 0),

                fw.class2_id,
                c2.class_name,
                fw.class3_id,
                c3.class_name,
                fw.class4_id,
                c4.class_name

            FROM faculty_workload fw

            INNER JOIN faculty f
                ON fw.faculty_id = f.id

            INNER JOIN classes c
                ON fw.class_id = c.id

            LEFT JOIN classes c2
                ON fw.class2_id = c2.id

            LEFT JOIN classes c3
                ON fw.class3_id = c3.id

            LEFT JOIN classes c4
                ON fw.class4_id = c4.id

            INNER JOIN subjects s
                ON fw.subject_id = s.id

            WHERE fw.faculty_id = ?

            ORDER BY
                c.class_name,
                CAST(
                    COALESCE(
                        fw.semester,
                        s.semester,
                        c.semester
                    ) AS INTEGER
                ),
                s.subject_code
            """,
            (faculty_id,)
        )

        return cursor.fetchall()

    finally:
        conn.close()


# =========================================================
# GET WORKLOADS BY CLASS
# =========================================================

def get_workloads_by_class(class_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT

                fw.id,

                c.class_name,

                s.subject_code,
                s.subject_name,

                f.name,

                fw.priority,
                fw.periods_per_week,

                fw.semester,

                COALESCE(fw.software_added_periods, 0),

                fw.class2_id,
                c2.class_name,
                fw.class3_id,
                c3.class_name,
                fw.class4_id,
                c4.class_name

            FROM faculty_workload fw

            INNER JOIN classes c
                ON fw.class_id = c.id

            LEFT JOIN classes c2
                ON fw.class2_id = c2.id

            LEFT JOIN classes c3
                ON fw.class3_id = c3.id

            LEFT JOIN classes c4
                ON fw.class4_id = c4.id

            INNER JOIN subjects s
                ON fw.subject_id = s.id

            INNER JOIN faculty f
                ON fw.faculty_id = f.id

            WHERE fw.class_id = ?
               OR fw.class2_id = ?
               OR fw.class3_id = ?
               OR fw.class4_id = ?

            ORDER BY
                CAST(
                    COALESCE(
                        fw.semester,
                        s.semester,
                        c.semester
                    ) AS INTEGER
                ),
                s.subject_code
            """,
            (class_id, class_id, class_id, class_id)
        )

        return cursor.fetchall()

    finally:
        conn.close()


# =========================================================
# UPDATE WORKLOAD
# =========================================================

def update_workload(
    workload_id,
    faculty_id,
    class_id,
    subject_id,
    priority,
    periods_per_week,
    semester=None,
    class2_id=None,
    class3_id=None,
    class4_id=None
):
    create_workload_table()

    conn = get_connection()

    try:
        # If semester was omitted, derive it from the subject.
        if semester is None:
            row = conn.execute(
                """
                SELECT semester
                FROM subjects
                WHERE id = ?
                LIMIT 1
                """,
                (subject_id,)
            ).fetchone()

            semester = row[0] if row else None

        normalized = normalize_semester(semester)

        if normalized is not None:
            semester = str(normalized)

        cursor = conn.execute(
            """
            UPDATE faculty_workload

            SET
                faculty_id = ?,
                class_id = ?,
                subject_id = ?,
                priority = ?,
                periods_per_week = ?,
                semester = ?,
                software_added_periods = 0,
                class2_id = ?,
                class3_id = ?,
                class4_id = ?

            WHERE id = ?
            """,
            (
                faculty_id,
                class_id,
                subject_id,
                priority,
                periods_per_week,
                semester,
                class2_id,
                class3_id,
                class4_id,
                workload_id
            )
        )

        conn.commit()

        if cursor.rowcount == 0:
            return False

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


# =========================================================
# DELETE WORKLOAD
# =========================================================

def delete_workload(workload_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            DELETE FROM faculty_workload
            WHERE id = ?
            """,
            (workload_id,)
        )

        conn.commit()

        if cursor.rowcount == 0:
            return False

        return True

    except sqlite3.Error:
        return False

    finally:
        conn.close()


# =========================================================
# TOTAL WORKLOAD FOR FACULTY
# =========================================================

def get_total_workload_for_faculty(faculty_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(periods_per_week),
                    0
                )

            FROM faculty_workload

            WHERE faculty_id = ?
            """,
            (faculty_id,)
        )

        result = cursor.fetchone()

        if result:
            return result[0]

        return 0

    finally:
        conn.close()


# =========================================================
# TOTAL WORKLOAD FOR CLASS
# =========================================================

def get_total_workload_for_class(class_id):
    create_workload_table()

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(periods_per_week),
                    0
                )

            FROM faculty_workload

            WHERE class_id = ?
               OR class2_id = ?
               OR class3_id = ?
               OR class4_id = ?
            """,
            (class_id, class_id, class_id, class_id)
        )

        result = cursor.fetchone()

        if result:
            return result[0]

        return 0

    finally:
        conn.close()


# =========================================================
# CHECK DUPLICATE WORKLOAD
# =========================================================

def workload_exists(
    faculty_id,
    class_id,
    subject_id,
    exclude_workload_id=None
):
    create_workload_table()

    conn = get_connection()

    try:
        if exclude_workload_id is None:
            cursor = conn.execute(
                """
                SELECT id
                FROM faculty_workload
                WHERE
                    faculty_id = ?
                    AND class_id = ?
                    AND subject_id = ?
                LIMIT 1
                """,
                (
                    faculty_id,
                    class_id,
                    subject_id
                )
            )

        else:
            cursor = conn.execute(
                """
                SELECT id
                FROM faculty_workload
                WHERE
                    faculty_id = ?
                    AND class_id = ?
                    AND subject_id = ?
                    AND id != ?
                LIMIT 1
                """,
                (
                    faculty_id,
                    class_id,
                    subject_id,
                    exclude_workload_id
                )
            )

        result = cursor.fetchone()

        return result is not None

    finally:
        conn.close()


# =========================================================
# CLEAR ALL WORKLOADS
# =========================================================

def clear_all_workloads():
    create_workload_table()

    conn = get_connection()

    try:
        conn.execute(
            """
            DELETE FROM faculty_workload
            """
        )

        conn.commit()

        return True

    except sqlite3.Error:
        return False

    finally:
        conn.close()


# =========================================================
# SOFTWARE WORKLOAD ADJUSTMENT HELPERS
# =========================================================

def get_software_added_periods(workload_id):
    """Return the number of periods automatically added by the software."""
    create_workload_table()
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT COALESCE(software_added_periods, 0)
            FROM faculty_workload
            WHERE id = ?
            LIMIT 1
            """,
            (workload_id,)
        ).fetchone()
        return int(row[0]) if row else 0
    finally:
        conn.close()


def increment_software_added_periods(workload_id, amount=1):
    """Increase both total periods and software-added attribution atomically."""
    if int(amount) <= 0:
        return True

    create_workload_table()
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE faculty_workload
            SET
                periods_per_week = periods_per_week + ?,
                software_added_periods =
                    COALESCE(software_added_periods, 0) + ?
            WHERE id = ?
            """,
            (int(amount), int(amount), workload_id)
        )
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        return False
    finally:
        conn.close()


def reset_software_added_periods(workload_id):
    """Clear only the software-added attribution for one workload row."""
    create_workload_table()
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE faculty_workload
            SET software_added_periods = 0
            WHERE id = ?
            """,
            (workload_id,)
        )
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        return False
    finally:
        conn.close()


# =========================================================
# INITIALIZE TABLE
# =========================================================

create_workload_table()
