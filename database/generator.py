import random
import re
import sqlite3
from collections import Counter, defaultdict

from database.database import get_connection
from database.workload import create_workload_table


# ============================================================
# TIMETABLE CONFIGURATION
# ============================================================

DAY_ORDERS = 6
PERIODS_PER_DAY = 5
TOTAL_SLOTS_PER_CLASS = DAY_ORDERS * PERIODS_PER_DAY

# Semester 1 is the only semester with all 30 weekly teaching periods.
# Semester 2+ reserves one weekly PT slot: the LAST period of one day.
# PT grouping is applied only to Semester 2+ by Department + Study Year.
SEMESTER_1_TEACHING_PERIODS = TOTAL_SLOTS_PER_CLASS
REQUIRED_TEACHING_PERIODS = 29
FREE_PERIOD = 5


def _semester_number(semester):
    """Return semester as an integer when possible."""
    if semester is None:
        return 0

    raw = str(semester).strip()

    try:
        return int(raw)
    except (TypeError, ValueError):
        pass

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
            "X": 10,
        }
        return roman_map.get(roman.group(1), 0)

    return 0


def _required_teaching_periods(semester):
    """Return weekly teaching capacity for the actual semester.

    Semester 1 has all 30 timetable cells available because it has NO PT
    period. Every semester from Semester 2 onward has 29 teaching cells
    because the last period of one day is reserved for PT.
    """
    return (
        SEMESTER_1_TEACHING_PERIODS
        if _semester_number(semester) == 1
        else REQUIRED_TEACHING_PERIODS
    )


def _has_free_period(semester):
    """Return True only for semesters that reserve a weekly PT period."""
    return _semester_number(semester) >= 2


def _study_year(semester):
    """
    Convert semester to academic year group.

        1-2   -> First Year
        3-4   -> Second Year
        5-6   -> Third Year
        7-8   -> Fourth Year
        9-10  -> Fifth Year
    """
    sem = _semester_number(semester)
    if sem <= 0:
        return 0
    return ((sem - 1) // 2) + 1


def _cohort_key(class_id, semester):
    """Unique timetable cohort = database class + actual semester."""
    return (class_id, _semester_number(semester))


def _normalize_department(value):
    """Normalize department text for PT grouping."""
    text = str(value or "").strip().casefold()
    return re.sub(r"\s+", " ", text) or "__unknown__"


def _free_day_group(info):
    """Return the PT/FREE sharing group: same department + same study year."""
    return (
        _normalize_department(info.get("department")),
        int(info.get("study_year") or _study_year(info.get("semester"))),
    )


def _get_class_departments(class_ids=None):
    """Return a mapping of class id -> department."""
    conn = get_connection()
    try:
        if class_ids:
            ids = sorted({int(x) for x in class_ids if x is not None})
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT id, department FROM classes WHERE id IN ({placeholders})",
                ids,
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, department FROM classes"
            ).fetchall()
        return {int(row[0]): (row[1] or "") for row in rows}
    finally:
        conn.close()


# ============================================================
# ============================================================
# CREATE TIMETABLE TABLE
# ============================================================

def create_timetable_table():
    """
    Creates/migrates the generated timetable table.

    Combined-class rows are stored twice (one row per class) with the
    same combined_group_id. This allows one faculty member to teach two
    combined classes in the same slot without allowing unrelated faculty
    clashes.
    """
    conn = get_connection()

    try:
        columns = conn.execute(
            "PRAGMA table_info(timetable)"
        ).fetchall()
        existing_columns = {row[1] for row in columns}

        if columns and "combined_group_id" not in existing_columns:
            conn.execute("ALTER TABLE timetable RENAME TO timetable_legacy")
            conn.execute(
                """
                CREATE TABLE timetable
                (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    day_order INTEGER NOT NULL,
                    period INTEGER NOT NULL,
                    class_id INTEGER NOT NULL,
                    semester TEXT NOT NULL,
                    subject_id INTEGER NOT NULL,
                    faculty_id INTEGER NOT NULL,
                    combined_group_id INTEGER NOT NULL DEFAULT 0,
                    classroom_id INTEGER,

                    UNIQUE(day_order, period, class_id, semester),
                    UNIQUE(day_order, period, faculty_id, combined_group_id, class_id),

                    FOREIGN KEY (class_id)
                        REFERENCES classes(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (subject_id)
                        REFERENCES subjects(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (faculty_id)
                        REFERENCES faculty(id)
                        ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO timetable
                (
                    id, day_order, period, class_id, semester,
                    subject_id, faculty_id, combined_group_id
                )
                SELECT
                    id, day_order, period, class_id, semester,
                    subject_id, faculty_id, 0
                FROM timetable_legacy
                """
            )
            conn.execute("DROP TABLE timetable_legacy")

        elif not columns:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS timetable
                (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    day_order INTEGER NOT NULL,
                    period INTEGER NOT NULL,
                    class_id INTEGER NOT NULL,
                    semester TEXT NOT NULL,
                    subject_id INTEGER NOT NULL,
                    faculty_id INTEGER NOT NULL,
                    combined_group_id INTEGER NOT NULL DEFAULT 0,
                    classroom_id INTEGER,

                    UNIQUE(day_order, period, class_id, semester),
                    UNIQUE(day_order, period, faculty_id, combined_group_id, class_id),

                    FOREIGN KEY (class_id)
                        REFERENCES classes(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (subject_id)
                        REFERENCES subjects(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (faculty_id)
                        REFERENCES faculty(id)
                        ON DELETE CASCADE
                )
                """
            )
        else:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS timetable
                (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    day_order INTEGER NOT NULL,
                    period INTEGER NOT NULL,
                    class_id INTEGER NOT NULL,
                    semester TEXT NOT NULL,
                    subject_id INTEGER NOT NULL,
                    faculty_id INTEGER NOT NULL,
                    combined_group_id INTEGER NOT NULL DEFAULT 0,
                    classroom_id INTEGER,

                    UNIQUE(day_order, period, class_id, semester),
                    UNIQUE(day_order, period, faculty_id, combined_group_id, class_id),

                    FOREIGN KEY (class_id)
                        REFERENCES classes(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (subject_id)
                        REFERENCES subjects(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (faculty_id)
                        REFERENCES faculty(id)
                        ON DELETE CASCADE
                )
                """
            )

        # Add the optional room link without changing existing timetable rows.
        current_columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(timetable)").fetchall()
        }
        if "classroom_id" not in current_columns:
            conn.execute("ALTER TABLE timetable ADD COLUMN classroom_id INTEGER")

        conn.commit()

    finally:
        conn.close()


# ============================================================
# ============================================================
# GET WORKLOADS
# ============================================================

def _get_workloads(target_class_id=None):
    """
    Gets semester-specific faculty workload assignments.

    Faculty Workload is the source of truth.

    Returned workload semester is:
        fw.semester
    with fallback to:
        subject semester
        class semester
    """
    create_workload_table()

    conn = get_connection()

    try:
        where_clause = ""
        params = ()

        if target_class_id is not None:
            where_clause = "WHERE fw.class_id = ? OR fw.class2_id = ? OR fw.class3_id = ? OR fw.class4_id = ?"
            params = (target_class_id, target_class_id, target_class_id, target_class_id)

        cursor = conn.execute(
            f"""
            SELECT
                fw.id,
                fw.faculty_id,
                fw.class_id,
                fw.subject_id,
                fw.priority,
                fw.periods_per_week,

                f.name,

                c.class_name,
                c.department,
                c.semester,
                c.academic_year,

                s.subject_code,
                s.subject_name,

                COALESCE(
                    NULLIF(TRIM(fw.semester), ''),
                    NULLIF(TRIM(s.semester), ''),
                    NULLIF(TRIM(c.semester), '')
                ) AS workload_semester,

                fw.class2_id,
                c2.class_name AS class2_name,
                c2.semester AS class2_semester,
                c2.academic_year AS class2_academic_year,
                fw.class3_id,
                c3.class_name AS class3_name,
                c3.semester AS class3_semester,
                c3.academic_year AS class3_academic_year,
                fw.class4_id,
                c4.class_name AS class4_name,
                c4.semester AS class4_semester,
                c4.academic_year AS class4_academic_year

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

            {where_clause}

            ORDER BY
                fw.class_id,
                CAST(
                    COALESCE(
                        NULLIF(TRIM(fw.semester), ''),
                        NULLIF(TRIM(s.semester), ''),
                        NULLIF(TRIM(c.semester), '')
                    ) AS INTEGER
                ),

                CASE
                    WHEN LOWER(TRIM(fw.priority)) = 'important'
                    THEN 0
                    ELSE 1
                END,

                fw.periods_per_week DESC,
                fw.id
            """,
            params
        )

        return cursor.fetchall()

    finally:
        conn.close()


# ============================================================
# ============================================================
# YEAR GROUP
# ============================================================

def _get_year_group(
    class_name,
    academic_year
):
    """
    Finds the year group.

    Examples:

        1st BCA -> 1st
        2nd BCA -> 2nd
        3rd BCA -> 3rd

        I BCA   -> 1st
        II BCA  -> 2nd
        III BCA -> 3rd
    """

    if class_name:

        text = str(
            class_name
        ).strip().lower()

        # -----------------------------------------------
        # Normal forms
        # -----------------------------------------------

        match = re.search(
            r"\b(1st|2nd|3rd|4th|5th|6th)\b",
            text
        )

        if match:

            return match.group(1)

        # -----------------------------------------------
        # Roman numeral forms
        # -----------------------------------------------

        roman_match = re.search(
            r"\b(i{1,3}|iv|v|vi)\b",
            text
        )

        if roman_match:

            roman = roman_match.group(1)

            roman_map = {
                "i": "1st",
                "ii": "2nd",
                "iii": "3rd",
                "iv": "4th",
                "v": "5th",
                "vi": "6th"
            }

            return roman_map.get(
                roman,
                roman
            )

    # -----------------------------------------------
    # Fallback
    # -----------------------------------------------

    if academic_year:

        return str(
            academic_year
        ).strip().lower()

    return "unknown"


# ============================================================
# ASSIGN FREE DAY ORDER
# ============================================================

def _assign_free_days(
    cohort_info,
    randomized=False,
    reserved_free_days_by_group=None
):
    """Assign the weekly PT day by Department + Study Year.

    Rules:
      * Semester 1 has NO PT slot and can use all 30 timetable cells.
      * Semester 2+ has one PT slot per week.
      * PT is always Period 5, the last period of the selected day.
      * Classes in the same Department AND same Study Year share the same PT day.
      * Different Department/Study-Year groups must use different PT days.
      * Existing single-class generation can reserve an already-established group day.

    Example:
      III BCA + III BSC in the same department share one PT day, while
      II BCA gets a different PT day because it belongs to a different study year.
    """
    reserved = reserved_free_days_by_group or {}

    group_members = defaultdict(list)
    group_keys = []

    for cohort_id, info in cohort_info.items():
        semester = info.get("semester")
        if not _has_free_period(semester):
            continue

        group_key = _free_day_group(info)
        if group_key not in group_members:
            group_keys.append(group_key)
        group_members[group_key].append(cohort_id)

    free_days = {
        cohort_id: None
        for cohort_id, info in cohort_info.items()
        if not _has_free_period(info.get("semester"))
    }

    if len(group_keys) > DAY_ORDERS:
        return None

    fixed_days = set()
    for group_key in group_keys:
        values = set(reserved.get(group_key, set()))
        if len(values) > 1:
            return None
        if values:
            fixed = next(iter(values))
            if fixed < 1 or fixed > DAY_ORDERS:
                return None
            if fixed in fixed_days:
                return None
            fixed_days.add(fixed)

    available = [
        day for day in range(1, DAY_ORDERS + 1)
        if day not in fixed_days
    ]

    ordered_groups = [
        group_key for group_key in group_keys
        if not reserved.get(group_key)
    ]

    if randomized:
        random.shuffle(available)
        random.shuffle(ordered_groups)
    else:
        available.sort(reverse=True)
        ordered_groups.sort()

    for group_key in group_keys:
        reserved_values = set(reserved.get(group_key, set()))
        if reserved_values:
            day = next(iter(reserved_values))
        else:
            if not available:
                return None
            day = available.pop(0)

        for cohort_id in group_members[group_key]:
            free_days[cohort_id] = day

    return free_days


# ============================================================
# ============================================================
# CREATE INDIVIDUAL TASKS
# ============================================================


def _build_tasks(
    workloads,
    cohort_info
):
    """Convert workload rows into individual scheduling tasks.

    A combined workload creates one task occurrence that occupies the same
    day/period for both Class 1 and Class 2. The faculty is assigned once.
    """
    workloads_by_cohort = {}

    for workload in workloads:
        cohort_id = workload["cohort_id"]
        workloads_by_cohort.setdefault(cohort_id, []).append(workload)

    tasks = []
    task_id = 1

    for cohort_id, cohort_workloads in workloads_by_cohort.items():
        total_periods = sum(int(item["periods_per_week"]) for item in cohort_workloads)
        semester = cohort_info[cohort_id]["semester"]
        available_periods = _required_teaching_periods(semester)

        if total_periods > available_periods:
            class_name = cohort_info[cohort_id]["class_name"]
            raise ValueError(
                f"{class_name} - Semester {semester} has {total_periods} assigned periods/week.\n\n"
                f"The maximum available teaching capacity is {available_periods} periods.\n\n"
                "Please reduce the workload periods."
            )

        for workload in cohort_workloads:
            periods = int(workload["periods_per_week"])
            for occurrence in range(periods):
                tasks.append(
                    {
                        "task_id": task_id,
                        "workload_id": workload["workload_id"],
                        "cohort_id": workload["cohort_id"],
                        "class_id": workload["class_id"],
                        "semester": workload["semester"],
                        "faculty_id": workload["faculty_id"],
                        "subject_id": workload["subject_id"],
                        "priority": workload["priority"],
                        "faculty_name": workload["faculty_name"],
                        "class_name": workload["class_name"],
                        "subject_code": workload["subject_code"],
                        "subject_name": workload["subject_name"],
                        "occurrence": occurrence,
                        "class2_id": workload.get("class2_id"),
                        "class2_name": workload.get("class2_name"),
                        "class2_semester": workload.get("class2_semester"),
                        "class2_cohort_id": workload.get("class2_cohort_id"),
                        "combined_classes": [dict(item) for item in workload.get("combined_classes", [])],
                        "is_lab": workload.get("is_lab", False)
                    }
                )
                task_id += 1

    return tasks

def _group_tasks_by_class(tasks):
    """Groups teaching tasks by semester cohort."""
    result = {}

    for task in tasks:
        cohort_id = task["cohort_id"]

        result.setdefault(
            cohort_id,
            []
        ).append(task)

    return result


# ============================================================
# ============================================================
# ALL 30 SLOTS
# ============================================================

def _all_slots():
    """
    Returns all 30 slots.

    Example:

        (1,1)
        (1,2)
        ...
        (6,5)
    """

    slots = []

    for day_order in range(
        1,
        DAY_ORDERS + 1
    ):

        for period in range(
            1,
            PERIODS_PER_DAY + 1
        ):

            slots.append(
                (
                    day_order,
                    period
                )
            )

    return slots


# ============================================================
# CLASS TEACHING SLOTS
# ============================================================

def _get_class_teaching_slots(
    free_day=None
):
    """
    Returns the usable teaching slots for a class.

    Semester 1:
        all 30 slots are teaching periods; there is no PT period.

    Semester 2+:
        29 teaching slots, excluding FREE_DAY + Period 5.
    """

    slots = []

    for day_order in range(
        1,
        DAY_ORDERS + 1
    ):

        for period in range(
            1,
            PERIODS_PER_DAY + 1
        ):

            if (
                free_day is not None
                and day_order == free_day
                and period == FREE_PERIOD
            ):
                continue

            slots.append(
                (
                    day_order,
                    period
                )
            )

    return slots



# ============================================================
# SLOT AVAILABILITY
# ============================================================

def _faculty_is_free(
    faculty_busy,
    faculty_id,
    day_order,
    period
):
    """
    Checks whether faculty is available.
    """

    return (
        day_order,
        period,
        faculty_id
    ) not in faculty_busy


# ============================================================
# SUBJECT HISTORY
# ============================================================

def _get_subject_history(
    class_schedule,
    subject_id
):
    """
    Returns previous slots for a subject
    inside one class.
    """

    result = []

    for data in class_schedule:

        if data[
            "subject_id"
        ] == subject_id:

            result.append(
                (
                    data[
                        "day_order"
                    ],

                    data[
                        "period"
                    ]
                )
            )

    return result


# ============================================================
# SCORE A SLOT
# ============================================================

def _score_candidate(
    task,
    day_order,
    period,
    class_schedule
):
    """
    Gives a score to a possible slot.

    Lower score = better.

    This is a SOFT scoring system.

    Hard constraints are handled separately:

        - class conflict
        - faculty conflict
        - FREE slot
    """

    subject_id = task[
        "subject_id"
    ]

    score = 0

    subject_history = _get_subject_history(
        class_schedule,
        subject_id
    )

    subject_days = [
        item[0]
        for item in subject_history
    ]

    # ------------------------------------------------
    # Prefer distributing subject across Day Orders.
    # ------------------------------------------------

    if day_order in subject_days:

        score += 500

    else:

        score -= 150

    # ------------------------------------------------
    # Avoid consecutive same subject.
    # ------------------------------------------------

    for old_day, old_period in subject_history:

        if old_day != day_order:
            continue

        difference = abs(
            old_period - period
        )

        if difference == 1:

            score += 1000

        elif difference == 2:

            score += 200

        elif difference >= 3:

            score -= 20

    # ------------------------------------------------
    # Balance number of periods in each day.
    # ------------------------------------------------

    day_load = sum(
        1
        for item in class_schedule
        if item[
            "day_order"
        ] == day_order
    )

    score += (
        day_load * 20
    )

    # ------------------------------------------------
    # Important subjects get preference for prime morning periods.
    # ------------------------------------------------

    is_important = str(task.get("priority", "")).strip().lower() == "important"
    if is_important:
        score += (period - 1) * 35
    else:
        score += (5 - period) * 10

    # Deterministic tie-breaker based on day and period
    score += (day_order * 2 + period)

    return score


# ============================================================
# PLACE ONE CLASS
# ============================================================

def _schedule_class(
    cohort_id,
    class_tasks,
    free_day,
    faculty_busy,
    class_busy,
    free_days,
    mode="efficient"
):
    """Schedule one cohort, keeping LAB workloads in consecutive periods.

    Normal workloads are scheduled one occurrence at a time.
    LAB workloads are split into short same-day blocks with a maximum of
    3 consecutive periods. For example, a 5-period LAB becomes 3+2 across
    different Day Orders, and each block is anchored at the start or end
    of its Day Order; a 4-period LAB becomes 2+2.

    Combined classes remain synchronized: every period in the LAB block is
    occupied by both Class 1 and Class 2 at the exact same day/period.
    """
    is_random = mode == "random"
    semester = class_tasks[0]["semester"] if class_tasks else None

    teaching_slots = _get_class_teaching_slots(
        free_day if _has_free_period(semester) else None
    )
    if is_random:
        teaching_slots = list(teaching_slots)
        random.shuffle(teaching_slots)

    # ------------------------------------------------------------
    # Convert individual occurrences into scheduling units.
    # LAB workloads are split into short consecutive blocks.
    #
    # Rules:
    #   * Maximum 3 consecutive LAB periods in one block.
    #   * A 5-period LAB becomes 3 + 2 (never 5 in one day).
    #   * Blocks are anchored to the start or end of a day, so we do
    #     not create isolated middle-only LAB runs around PT/lunch.
    #   * Blocks belonging to the same LAB workload are placed on
    #     different Day Orders.
    # ------------------------------------------------------------
    units = []
    grouped_lab = {}

    def lab_block_lengths(total_periods):
        """Split a LAB workload into blocks of at most 3 periods.

        The partition uses only 3s and 2s whenever possible, which means
        a 5-period LAB is always 3+2, a 4-period LAB is 2+2, and a
        6-period LAB is 3+3. A single period remains a 1-period block.
        """
        total_periods = int(total_periods)
        if total_periods <= 0:
            return []
        if total_periods == 1:
            return [1]

        q, r = divmod(total_periods, 3)
        if r == 0:
            return [3] * q
        if r == 2:
            return [3] * q + [2]

        # r == 1. Replace one 3 with two 2s so no 1-period remainder
        # is created (4 -> 2+2, 7 -> 3+2+2, 10 -> 3+3+2+2, ...).
        if q >= 1:
            return [3] * (q - 1) + [2, 2]
        return [1]

    for task in class_tasks:
        if task.get("is_lab"):
            key = (task["workload_id"], task["subject_id"])
            grouped_lab.setdefault(key, []).append(task)
        else:
            units.append({"tasks": [task], "is_lab": False})

    for lab_key, lab_tasks in grouped_lab.items():
        ordered = sorted(lab_tasks, key=lambda t: int(t.get("occurrence", 0)))
        lengths = lab_block_lengths(len(ordered))
        cursor = 0
        for block_index, block_length in enumerate(lengths):
            block_tasks = ordered[cursor:cursor + block_length]
            cursor += block_length
            units.append({
                "tasks": block_tasks,
                "is_lab": True,
                "lab_group_key": lab_key,
                "lab_block_index": block_index,
                "lab_block_count": len(lengths),
            })

    if is_random:
        random.shuffle(units)
    else:
        units.sort(
            key=lambda unit: (
                0 if str(unit["tasks"][0].get("priority", "")).strip().lower() == "important" else 1,
                0 if unit["is_lab"] else 1,
                -len(unit["tasks"]),
                int(unit["tasks"][0].get("subject_id", 0)),
                int(unit["tasks"][0].get("task_id", 0))
            )
        )

    class_schedule = []
    used_slots = set()
    scheduled_lab_days = {}

    def secondary_slot_is_teaching(task, day_order, period):
        for secondary in task.get("combined_classes", []):
            if secondary["cohort_id"] == cohort_id:
                continue
            sec_sem = _semester_number(secondary.get("semester"))
            sec_free_day = free_days.get(secondary["cohort_id"])
            if sec_free_day is not None and _has_free_period(sec_sem):
                if day_order == sec_free_day and period == FREE_PERIOD:
                    return False
        return True

    def slot_is_available(task, day_order, period):
        key = (day_order, period)

        # Semester 2+ reserves the last period on the assigned FREE/PT day.
        if (
            free_day is not None
            and day_order == free_day
            and period == FREE_PERIOD
        ):
            return False

        if key in used_slots:
            return False
        if key in class_busy.setdefault(cohort_id, set()):
            return False

        for secondary in task.get("combined_classes", []):
            secondary_cohort = secondary["cohort_id"]
            if secondary_cohort == cohort_id:
                continue
            if key in class_busy.setdefault(secondary_cohort, set()):
                return False
            if not secondary_slot_is_teaching(task, day_order, period):
                return False

        return _faculty_is_free(
            faculty_busy,
            task["faculty_id"],
            day_order,
            period
        )

    def unit_slots(unit, start_day, start_period):
        length = len(unit["tasks"])
        if not unit["is_lab"]:
            return [(start_day, start_period)]
        return [
            (start_day, start_period + offset)
            for offset in range(length)
        ]

    def candidate_is_available(unit, day_order, period):
        # LAB must stay inside one Day Order and use only a start/end block.
        length = len(unit["tasks"])
        if unit["is_lab"]:
            if period + length - 1 > PERIODS_PER_DAY:
                return False

            allowed_starts = {1, PERIODS_PER_DAY - length + 1}
            if period not in allowed_starts:
                return False

            # Do not put two blocks from the same LAB workload on the same day.
            lab_key = unit.get("lab_group_key")
            if lab_key is not None and day_order in scheduled_lab_days.get(lab_key, set()):
                return False

        for offset, task in enumerate(unit["tasks"]):
            slot_period = period + offset if unit["is_lab"] else period
            if not slot_is_available(task, day_order, slot_period):
                return False
        return True

    def score_unit(unit, day_order, period):
        # Score the first task/slot, then lightly account for the rest of a LAB block.
        first = unit["tasks"][0]
        score = _score_candidate(
            first,
            day_order,
            period,
            class_schedule
        )
        if unit["is_lab"]:
            for offset in range(1, len(unit["tasks"])):
                score += (period + offset - 1) * 2
        return score

    def make_entry(task, day_order, period, class_id, semester, combined_group_id):
        return {
            "task_id": task["task_id"],
            "workload_id": task["workload_id"],
            "day_order": day_order,
            "period": period,
            "class_id": class_id,
            "semester": semester,
            "subject_id": task["subject_id"],
            "faculty_id": task["faculty_id"],
            "combined_group_id": combined_group_id
        }

    def backtrack(units_left):
        if not units_left:
            return True

        best_unit = None
        best_candidates = None

        for unit in units_left:
            candidates = []
            for day_order in range(1, DAY_ORDERS + 1):
                max_start = PERIODS_PER_DAY - len(unit["tasks"]) + 1 if unit["is_lab"] else PERIODS_PER_DAY
                for period in range(1, max_start + 1):
                    if not candidate_is_available(unit, day_order, period):
                        continue
                    score = score_unit(unit, day_order, period)
                    if is_random:
                        score += random.randint(-400, 400)
                    candidates.append((score, day_order, period))

            if not candidates:
                return False

            if best_candidates is None or len(candidates) < len(best_candidates):
                best_unit = unit
                best_candidates = candidates
            elif len(candidates) == len(best_candidates):
                current_important = str(unit["tasks"][0]["priority"]).strip().lower() == "important"
                best_important = str(best_unit["tasks"][0]["priority"]).strip().lower() == "important"
                if current_important and not best_important:
                    best_unit = unit
                    best_candidates = candidates

        best_candidates.sort(key=lambda item: item[0])
        selected_candidates = list(best_candidates[:min(len(best_candidates), 12)])
        if is_random:
            random.shuffle(selected_candidates)

        for _, day_order, period in selected_candidates:
            block_slots = unit_slots(best_unit, day_order, period)
            secondary_added_slots = []
            faculty_keys = []
            primary_entries = []
            secondary_entries = []
            combined_group_id = int(best_unit["tasks"][0]["workload_id"]) if best_unit["tasks"][0].get("combined_classes") else 0

            valid = True
            for task, (slot_day, slot_period) in zip(best_unit["tasks"], block_slots):
                if not slot_is_available(task, slot_day, slot_period):
                    valid = False
                    break

                key = (slot_day, slot_period)
                used_slots.add(key)
                class_busy.setdefault(cohort_id, set()).add(key)

                for secondary in task.get("combined_classes", []):
                    secondary_cohort = secondary["cohort_id"]
                    if secondary_cohort == cohort_id:
                        continue
                    class_busy.setdefault(secondary_cohort, set()).add(key)
                    secondary_added_slots.append((secondary_cohort, key))

                faculty_key = (slot_day, slot_period, task["faculty_id"])
                faculty_busy.add(faculty_key)
                faculty_keys.append(faculty_key)

                primary_entries.append(
                    make_entry(
                        task,
                        slot_day,
                        slot_period,
                        task["class_id"],
                        task["semester"],
                        combined_group_id
                    )
                )

                for secondary in task.get("combined_classes", []):
                    if secondary["cohort_id"] == cohort_id:
                        continue
                    secondary_entries.append(
                        make_entry(
                            task,
                            slot_day,
                            slot_period,
                            secondary["class_id"],
                            secondary["semester"],
                            combined_group_id
                        )
                    )

            if not valid:
                for fk in faculty_keys:
                    faculty_busy.discard(fk)
                for key in block_slots:
                    used_slots.discard(key)
                    class_busy.setdefault(cohort_id, set()).discard(key)
                for secondary, key in secondary_added_slots:
                    class_busy.setdefault(secondary, set()).discard(key)
                continue

            class_schedule.extend(primary_entries)
            class_schedule.extend(secondary_entries)

            lab_group_key = best_unit.get("lab_group_key") if best_unit.get("is_lab") else None
            if lab_group_key is not None:
                scheduled_lab_days.setdefault(lab_group_key, set()).add(day_order)

            next_units = [u for u in units_left if u is not best_unit]
            if backtrack(next_units):
                return True

            # Remove exactly the entries added for this unit.
            added_count = len(primary_entries) + len(secondary_entries)
            if added_count:
                del class_schedule[-added_count:]

            for fk in faculty_keys:
                faculty_busy.discard(fk)
            for key in block_slots:
                used_slots.discard(key)
                class_busy.setdefault(cohort_id, set()).discard(key)
            for secondary, key in secondary_added_slots:
                class_busy.setdefault(secondary, set()).discard(key)

            if lab_group_key is not None:
                days = scheduled_lab_days.get(lab_group_key, set())
                days.discard(day_order)
                if not days:
                    scheduled_lab_days.pop(lab_group_key, None)

        return False

    if not backtrack(units):
        return None

    return class_schedule

# ============================================================
# ============================================================
# GENERATE COMPLETE TIMETABLE
# ============================================================

def _generate_random_robust(
    tasks,
    cohort_info,
    max_restarts=60,
    free_days_override=None,
    reserved_faculty_busy=None,
    reserved_class_busy=None,
    mode="random",
    return_free_days=False
):
    """Generate an all-class timetable for Random mode using randomized
    constructive scheduling with repeated restarts.

    This intentionally avoids the fragile class-by-class greedy path used by
    the older random-mode solver. Hard constraints are enforced directly:
    class conflicts, faculty conflicts, semester FREE/PT slots, and LAB block
    rules. Repeated lightweight restarts provide randomness without relying
    on a deep backtracking search.
    """
    if not tasks:
        return None

    faculty_total = Counter(task["faculty_id"] for task in tasks)
    class_total = Counter(task["cohort_id"] for task in tasks)

    # Build LAB blocks once for this workload set.
    grouped_lab = defaultdict(list)
    normal_tasks = []
    for task in tasks:
        if task.get("is_lab"):
            key = (
                task["cohort_id"],
                task["workload_id"],
                task["subject_id"],
            )
            grouped_lab[key].append(task)
        else:
            normal_tasks.append(task)

    def lab_block_lengths(total_periods):
        total_periods = int(total_periods)
        if total_periods <= 0:
            return []
        if total_periods <= 3:
            return [total_periods]
        q, r = divmod(total_periods, 3)
        if r == 0:
            return [3] * q
        if r == 2:
            return [3] * q + [2]
        # r == 1: avoid a one-period remainder.
        return [3] * (q - 1) + [2, 2]

    lab_groups = {}
    for key, group in grouped_lab.items():
        lab_groups[key] = sorted(
            group,
            key=lambda item: int(item.get("occurrence", 0)),
        )

    for _restart in range(max_restarts):
        if free_days_override is not None:
            free_days = dict(free_days_override)
        else:
            free_days = _assign_free_days(
                cohort_info,
                randomized=(mode == "random"),
            )
        if free_days is None:
            continue

        units = []

        for lab_key, lab_tasks in lab_groups.items():
            lengths = lab_block_lengths(len(lab_tasks))
            cursor = 0
            for block_index, block_length in enumerate(lengths):
                block_tasks = lab_tasks[cursor:cursor + block_length]
                cursor += block_length
                units.append({
                    "is_lab": True,
                    "tasks": block_tasks,
                    "lab_group_key": lab_key,
                    "block_index": block_index,
                })

        for task in normal_tasks:
            units.append({
                "is_lab": False,
                "tasks": [task],
                "lab_group_key": None,
                "block_index": 0,
            })

        # Randomized but constraint-aware ordering. LABs and highly loaded
        # faculty/classes are handled first so dense schedules get room to fit.
        if mode == "random":
            random.shuffle(units)
        units.sort(
            key=lambda unit: (
                0 if unit["is_lab"] else 1,
                -len(unit["tasks"]),
                -max(
                    faculty_total.get(task["faculty_id"], 0)
                    for task in unit["tasks"]
                ),
                -class_total.get(unit["tasks"][0]["cohort_id"], 0),
                random.random() if mode == "random" else 0,
            )
        )

        occupied_class = set(reserved_class_busy or set())
        occupied_faculty = set(reserved_faculty_busy or set())
        scheduled_lab_days = defaultdict(set)
        day_load = Counter()
        subject_days = defaultdict(set)
        entries = []
        failed = False

        for unit in units:
            tasks_in_unit = unit["tasks"]
            block_length = len(tasks_in_unit)
            candidates = []

            for day_order in range(1, DAY_ORDERS + 1):
                lab_key = unit.get("lab_group_key")
                if (
                    unit["is_lab"]
                    and lab_key is not None
                    and day_order in scheduled_lab_days[lab_key]
                ):
                    continue

                if unit["is_lab"]:
                    starts = (
                        1,
                        PERIODS_PER_DAY - block_length + 1,
                    )
                else:
                    starts = range(1, PERIODS_PER_DAY + 1)

                for start_period in starts:
                    if start_period < 1:
                        continue
                    if start_period + block_length - 1 > PERIODS_PER_DAY:
                        continue

                    slots = [
                        (day_order, start_period + offset)
                        for offset in range(block_length)
                    ]

                    valid = True
                    for task, (slot_day, slot_period) in zip(
                        tasks_in_unit,
                        slots,
                    ):
                        primary_cohort = task["cohort_id"]
                        secondary_classes = task.get("combined_classes", [])

                        if (
                            _has_free_period(task["semester"])
                            and free_days.get(primary_cohort) == slot_day
                            and slot_period == FREE_PERIOD
                        ):
                            valid = False
                            break

                        if (
                            slot_day,
                            slot_period,
                            primary_cohort,
                        ) in occupied_class:
                            valid = False
                            break

                        if (
                            slot_day,
                            slot_period,
                            task["faculty_id"],
                        ) in occupied_faculty:
                            valid = False
                            break

                        for secondary in secondary_classes:
                            secondary_cohort = secondary["cohort_id"]
                            if secondary_cohort == primary_cohort:
                                continue
                            if (
                                _has_free_period(secondary.get("semester"))
                                and free_days.get(secondary_cohort) == slot_day
                                and slot_period == FREE_PERIOD
                            ) or (slot_day, slot_period, secondary_cohort) in occupied_class:
                                valid = False
                                break
                        if not valid:
                            break

                    if not valid:
                        continue

                    first_task = tasks_in_unit[0]
                    cohort = first_task["cohort_id"]
                    subject_key = (
                        cohort,
                        first_task["subject_id"],
                    )

                    score = (
                        day_load[(cohort, day_order)] * 20
                        + (300 if day_order in subject_days[subject_key] else 0)
                    )

                    if (
                        str(first_task.get("priority", "")).strip().lower()
                        == "important"
                    ):
                        score += (start_period - 1) * 15
                    else:
                        score += (PERIODS_PER_DAY - start_period) * 5

                    # Random mode gets a small variation; Efficient mode stays deterministic.
                    if mode == "random":
                        score += random.randint(0, 80)
                    candidates.append((score, slots))

            if not candidates:
                failed = True
                break

            candidates.sort(key=lambda item: item[0])
            shortlist = candidates[:min(8, len(candidates))]
            if mode == "random":
                selected_slots = random.choice(shortlist)[1]
            else:
                selected_slots = shortlist[0][1]

            for task, (slot_day, slot_period) in zip(
                tasks_in_unit,
                selected_slots,
            ):
                primary_cohort = task["cohort_id"]
                secondary_classes = task.get("combined_classes", [])

                occupied_class.add(
                    (slot_day, slot_period, primary_cohort)
                )
                occupied_faculty.add(
                    (slot_day, slot_period, task["faculty_id"])
                )

                entries.append({
                    "task_id": task["task_id"],
                    "workload_id": task["workload_id"],
                    "day_order": slot_day,
                    "period": slot_period,
                    "class_id": task["class_id"],
                    "semester": task["semester"],
                    "subject_id": task["subject_id"],
                    "faculty_id": task["faculty_id"],
                    "combined_group_id": (
                        int(task["workload_id"])
                        if secondary_classes
                        else 0
                    ),
                })

                day_load[(primary_cohort, slot_day)] += 1
                subject_days[subject_key].add(slot_day)

                for secondary in secondary_classes:
                    secondary_cohort = secondary["cohort_id"]
                    if secondary_cohort == primary_cohort:
                        continue
                    occupied_class.add((slot_day, slot_period, secondary_cohort))
                    day_load[(secondary_cohort, slot_day)] += 1
                    entries.append({
                        "task_id": task["task_id"],
                        "workload_id": task["workload_id"],
                        "day_order": slot_day,
                        "period": slot_period,
                        "class_id": secondary["class_id"],
                        "semester": secondary["semester"],
                        "subject_id": task["subject_id"],
                        "faculty_id": task["faculty_id"],
                        "combined_group_id": int(task["workload_id"]),
                    })

            if unit["is_lab"]:
                lab_key = unit["lab_group_key"]
                scheduled_lab_days[lab_key].add(selected_slots[0][0])

        if failed:
            continue

        timetable = {}
        for entry in entries:
            key = (
                entry["day_order"],
                entry["period"],
                entry["class_id"],
                _semester_number(entry["semester"]),
            )
            timetable[key] = entry

        expected_entries = sum(
            1 + sum(1 for item in task.get("combined_classes", []) if item["cohort_id"] != task.get("cohort_id"))
            for task in tasks
        )
        if len(timetable) != expected_entries:
            continue

        if _validate_schedule(
            timetable,
            cohort_info,
            free_days,
        ):
            if return_free_days:
                return timetable, free_days
            return timetable

    return None

def _generate_once(
    tasks,
    cohort_info,
    free_days,
    mode="efficient",
    reserved_faculty_busy=None,
    reserved_class_busy=None
):
    """Generate one complete semester-aware timetable."""
    tasks_by_cohort = _group_tasks_by_class(
        tasks
    )

    faculty_total = {}

    for task in tasks:
        faculty_id = task["faculty_id"]

        faculty_total[faculty_id] = (
            faculty_total.get(faculty_id, 0)
            + 1
        )

    cohort_priority = {}

    for cohort_id, cohort_tasks in tasks_by_cohort.items():
        score = 0
        faculty_counts = {}

        for task in cohort_tasks:
            faculty_id = task["faculty_id"]

            faculty_counts[faculty_id] = (
                faculty_counts.get(faculty_id, 0)
                + 1
            )

        for faculty_id, count in faculty_counts.items():
            score += (
                count
                * faculty_total.get(
                    faculty_id,
                    0
                )
            )

        for task in cohort_tasks:
            if (
                str(task["priority"]).strip().lower()
                == "important"
            ):
                score += 10

        cohort_priority[cohort_id] = score

    cohort_ids = list(tasks_by_cohort.keys())

    if mode == "random":
        random.shuffle(cohort_ids)
    else:
        cohort_ids.sort(
            key=lambda cid: (
                cohort_priority.get(cid, 0),
                -int(cid[0]),
                -int(cid[1])
            ),
            reverse=True
        )

    faculty_busy = set(
        reserved_faculty_busy or set()
    )

    class_busy = {
        cohort_id: set(slots)
        for cohort_id, slots in (reserved_class_busy or {}).items()
    }

    all_entries = []

    for cohort_id in cohort_ids:
        result = _schedule_class(
            cohort_id,
            tasks_by_cohort[cohort_id],
            free_days.get(cohort_id),
            faculty_busy,
            class_busy,
            free_days,
            mode=mode
        )

        if result is None:
            return None

        all_entries.extend(result)

    timetable = {}

    for entry in all_entries:
        key = (
            entry["day_order"],
            entry["period"],
            entry["class_id"],
            _semester_number(entry["semester"])
        )

        timetable[key] = entry

    return timetable


# ============================================================
# ============================================================
# VALIDATE COMPLETE TIMETABLE
# ============================================================


def _validate_schedule(
    timetable,
    cohort_info,
    free_days,
    reserved_free_days_by_group=None
):
    """
    Final semester-aware validation.

    Partial workload is intentionally allowed.

    Hard rules:
        - no duplicate class/semester/day/period
        - no faculty clash
        - Semester 2+ cannot use its reserved PT slot
        - Semester 1 can use all 30 weekly slots
        - same department + study year cohorts share one PT day
        - different department/year groups use different PT days
    """
    reserved = reserved_free_days_by_group or {}

    # ========================================================
    # COHORT VALIDATION
    # ========================================================

    for cohort_id, info in cohort_info.items():

        entries = [
            data
            for data in timetable.values()
            if (
                data["class_id"],
                _semester_number(data["semester"])
            ) == cohort_id
        ]

        semester = info.get("semester")
        max_periods = _required_teaching_periods(semester)

        if len(entries) > max_periods:
            return False

        # Semester 2+ has one reserved PT slot. Semester 1 has none.
        if _has_free_period(semester):
            expected_free_day = free_days.get(cohort_id)

            if expected_free_day is None:
                return False

            expected_free = (
                expected_free_day,
                FREE_PERIOD
            )

            for item in entries:
                if (
                    item["day_order"],
                    item["period"]
                ) == expected_free:
                    return False

    # ========================================================
    # PT-DAY GROUP VALIDATION
    # ========================================================

    free_days_by_group = {}
    group_days = {}

    for cohort_id, info in cohort_info.items():
        semester = info.get("semester")

        if not _has_free_period(semester):
            continue

        free_day = free_days.get(cohort_id)

        if free_day is None:
            return False

        group_key = _free_day_group(info)

        # Every cohort in the same department + study year must share one PT day.
        previous = free_days_by_group.get(group_key)
        if previous is not None and previous != free_day:
            return False
        free_days_by_group[group_key] = free_day
        group_days[group_key] = free_day

    # Every distinct department/year group must have a distinct PT day.
    days = list(group_days.values())
    if len(days) != len(set(days)):
        return False

    # Existing classes may already have reserved group PT days.
    for group_key, used in reserved.items():
        assigned = free_days_by_group.get(group_key)
        if not used:
            continue
        if len(set(used)) != 1:
            return False
        reserved_day = next(iter(set(used)))
        if assigned is not None and assigned != reserved_day:
            return False

    # ========================================================
    # CLASS / FACULTY CONFLICT CHECK
    # ========================================================

    occupied_class_slots = set()
    occupied_faculty_slots = set()
    occupied_combined_faculty_slots = set()

    for entry in timetable.values():
        class_key = (
            entry["day_order"],
            entry["period"],
            entry["class_id"],
            _semester_number(entry["semester"])
        )
        faculty_key = (
            entry["day_order"],
            entry["period"],
            entry["faculty_id"]
        )
        combined_group_id = int(entry.get("combined_group_id", 0) or 0)

        if class_key in occupied_class_slots:
            return False

        if faculty_key in occupied_faculty_slots:
            if combined_group_id == 0:
                return False
            if (
                entry["day_order"],
                entry["period"],
                entry["faculty_id"],
                combined_group_id
            ) not in occupied_combined_faculty_slots:
                return False

        occupied_class_slots.add(class_key)
        occupied_faculty_slots.add(faculty_key)
        if combined_group_id:
            occupied_combined_faculty_slots.add(
                (
                    entry["day_order"],
                    entry["period"],
                    entry["faculty_id"],
                    combined_group_id
                )
            )

    return True

def _assign_rooms_to_timetable(conn, generated_entries):
    """Assign available rooms per slot and refresh retained timetable rooms.

    Rows that represent a combined workload share one room. Independent
    simultaneous classes receive different rooms. Existing day/period entries
    are kept; only their classroom_id is refreshed.
    """
    room_rows = conn.execute(
        "SELECT id FROM classrooms ORDER BY room_number"
    ).fetchall()
    room_ids = [row[0] for row in room_rows]

    existing_rows = conn.execute(
        """
        SELECT id, day_order, period, class_id, semester,
               subject_id, faculty_id, combined_group_id
        FROM timetable
        ORDER BY day_order, period, class_id
        """
    ).fetchall()

    entries = []
    for row in existing_rows:
        entries.append({
            "_existing_id": row[0],
            "day_order": row[1],
            "period": row[2],
            "class_id": row[3],
            "semester": row[4],
            "subject_id": row[5],
            "faculty_id": row[6],
            "combined_group_id": row[7],
        })
    entries.extend(generated_entries)

    if not room_ids:
        for entry in entries:
            entry["classroom_id"] = None
            if entry.get("_existing_id") is not None:
                conn.execute(
                    "UPDATE timetable SET classroom_id = NULL WHERE id = ?",
                    (entry["_existing_id"],),
                )
        return

    by_slot = defaultdict(list)
    for entry in entries:
        slot = (int(entry["day_order"]), int(entry["period"]))
        combined_id = int(entry.get("combined_group_id", 0) or 0)
        event_key = (
            ("combined", combined_id)
            if combined_id
            else ("class", int(entry["class_id"]), str(entry["semester"]))
        )
        by_slot[slot].append((event_key, entry))

    for (day_order, period), slot_entries in by_slot.items():
        events = {}
        for event_key, entry in slot_entries:
            events.setdefault(event_key, []).append(entry)

        if len(events) > len(room_ids):
            raise ValueError(
                f"Not enough classrooms for Day Order {day_order}, "
                f"Period {period}. {len(events)} separate classes need rooms, "
                f"but only {len(room_ids)} room(s) are available."
            )

        ordered_events = sorted(
            events.items(),
            key=lambda item: min(int(row["class_id"]) for row in item[1]),
        )
        for room_id, (_event_key, event_entries) in zip(room_ids, ordered_events):
            for entry in event_entries:
                entry["classroom_id"] = room_id
                if entry.get("_existing_id") is not None:
                    conn.execute(
                        "UPDATE timetable SET classroom_id = ? WHERE id = ?",
                        (room_id, entry["_existing_id"]),
                    )


def _save_timetable(
    timetable,
    target_class_id=None,
    free_days=None,
    cohort_info=None
):
    """
    Save generated timetable.

    target_class_id:
        regenerate all semester cohorts belonging to one database class.

    Otherwise:
        replace the entire generated timetable.
    """
    create_timetable_table()
    create_pt_day_table()

    conn = get_connection()

    try:
        if target_class_id is not None:
            # Remove PT metadata only for the Department + Study Year groups
            # being regenerated; other groups keep their existing PT day.
            if cohort_info:
                affected_groups = {
                    _free_day_group(info)
                    for info in cohort_info.values()
                    if _has_free_period(info.get("semester"))
                }
                for dept, study_year in affected_groups:
                    conn.execute(
                        "DELETE FROM timetable_pt_days WHERE LOWER(TRIM(department)) = LOWER(TRIM(?)) AND study_year = ?",
                        (dept, study_year),
                    )

            conn.execute(
                """
                DELETE FROM timetable
                WHERE class_id = ?
                   OR combined_group_id IN (
                        SELECT id
                        FROM faculty_workload
                        WHERE class_id = ?
                           OR class2_id = ?
                           OR class3_id = ?
                           OR class4_id = ?
                   )
                """,
                (target_class_id, target_class_id, target_class_id, target_class_id, target_class_id)
            )
        else:
            conn.execute(
                "DELETE FROM timetable"
            )
            conn.execute(
                "DELETE FROM timetable_pt_days"
            )

        # Persist the exact PT day selected by the generator.
        if free_days and cohort_info:
            saved_groups = set()
            for cohort_id, info in cohort_info.items():
                if not _has_free_period(info.get("semester")):
                    continue
                day = free_days.get(cohort_id)
                if day is None:
                    continue
                group_key = _free_day_group(info)
                if group_key in saved_groups:
                    continue
                saved_groups.add(group_key)
                dept, study_year = group_key
                conn.execute(
                    """
                    INSERT INTO timetable_pt_days (department, study_year, day_order)
                    VALUES (?, ?, ?)
                    ON CONFLICT(department, study_year)
                    DO UPDATE SET day_order = excluded.day_order
                    """,
                    (dept, study_year, int(day)),
                )

        generated_entries = list(timetable.values())
        _assign_rooms_to_timetable(conn, generated_entries)

        for data in generated_entries:
            conn.execute(
                """
                INSERT INTO timetable
                (
                    day_order,
                    period,
                    class_id,
                    semester,
                    subject_id,
                    faculty_id,
                    combined_group_id,
                    classroom_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["day_order"],
                    data["period"],
                    data["class_id"],
                    str(
                        _semester_number(
                            data["semester"]
                        )
                    ),
                    data["subject_id"],
                    data["faculty_id"],
                    int(data.get("combined_group_id", 0) or 0),
                    data.get("classroom_id")
                )
            )

        conn.commit()

    except sqlite3.Error as error:
        conn.rollback()

        raise ValueError(
            f"Unable to save timetable:\n{error}"
        )

    except ValueError:
        conn.rollback()
        raise

    finally:
        conn.close()



# ============================================================
# WORKLOAD GAP REPORT
# ============================================================

def get_workload_gaps(target_class_id=None):
    """
    Return classes/semester cohorts whose entered workload is below
    the available weekly teaching capacity.

    This is informational only.

    The generator is allowed to continue with partial workload.
    """
    create_workload_table()

    raw_workloads = _get_workloads(
        target_class_id=target_class_id
    )

    totals = {}

    for row in raw_workloads:
        (
            workload_id,
            faculty_id,
            class_id,
            subject_id,
            priority,
            periods_per_week,
            faculty_name,
            class_name,
            department,
            class_total_semesters,
            academic_year,
            subject_code,
            subject_name,
            workload_semester,
            class2_id,
            class2_name,
            class2_semester_raw,
            class2_academic_year,
            class3_id,
            class3_name,
            class3_semester_raw,
            class3_academic_year,
            class4_id,
            class4_name,
            class4_semester_raw,
            class4_academic_year
        ) = row

        members = [
            (class_id, class_name, workload_semester, academic_year),
            (class2_id, class2_name, class2_semester_raw, class2_academic_year),
            (class3_id, class3_name, class3_semester_raw, class3_academic_year),
            (class4_id, class4_name, class4_semester_raw, class4_academic_year),
        ]
        seen_members = set()
        for member_id, member_name, member_semester_raw, member_year in members:
            if member_id is None:
                continue
            member_semester = _semester_number(member_semester_raw)
            member_key = (member_id, member_semester)
            if member_semester <= 0 or member_key in seen_members:
                continue
            seen_members.add(member_key)
            if member_key not in totals:
                totals[member_key] = {
                    "class_id": member_id,
                    "class_name": member_name,
                    "semester": member_semester,
                    "academic_year": member_year,
                    "assigned": 0
                }
            totals[member_key]["assigned"] += int(periods_per_week)

    # Include database classes with ZERO workload too.
    conn = get_connection()

    try:
        if target_class_id is not None:
            rows = conn.execute(
                """
                SELECT
                    id,
                    class_name,
                    semester,
                    academic_year
                FROM classes
                WHERE id = ?
                ORDER BY id
                """,
                (target_class_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT
                    id,
                    class_name,
                    semester,
                    academic_year
                FROM classes
                ORDER BY id
                """
            ).fetchall()
    finally:
        conn.close()

    for row in rows:

        class_id = row[0]
        class_name = row[1]
        semester = _semester_number(
            row[2]
        )

        if semester <= 0:
            continue

        key = (
            class_id,
            semester
        )

        if key not in totals:
            totals[key] = {
                "class_id": class_id,
                "class_name": class_name,
                "semester": semester,
                "academic_year": row[3],
                "assigned": 0
            }

    result = []

    for info in totals.values():

        required = _required_teaching_periods(
            info["semester"]
        )

        assigned = int(
            info["assigned"]
        )

        if assigned < required:

            result.append(
                {
                    **info,
                    "required": required,
                    "remaining": required - assigned
                }
            )

    result.sort(
        key=lambda item: (
            item["class_name"].lower(),
            item["semester"]
        )
    )

    return result


# ============================================================
# ============================================================
# PUBLIC GENERATE FUNCTION
# ============================================================


def generate_timetable(
    max_attempts=300,
    target_class_id=None,
    mode="efficient"
):
    """
    Generate timetable from whatever workload the user has entered.

    IMPORTANT:
        Full 29/30-period workload is NOT mandatory.

    If a class has fewer assigned periods than its available weekly
    teaching capacity, only the entered workload is scheduled.
    Remaining timetable cells are left empty.

    Example:
        Semester 3 -> 18 entered periods
        Required capacity -> 29
        Result -> 18 scheduled cells + remaining empty cells.

    An error is raised only when:
        - there is no workload at all
        - workload exceeds semester capacity
        - faculty workload exceeds 30 slots/week
        - hard scheduling conflicts make generation impossible
    """
    if target_class_id is not None:
        return generate_timetable_for_class(
            target_class_id,
            max_attempts=max_attempts,
            mode=mode
        )

    create_workload_table()
    create_timetable_table()

    raw_workloads = _get_workloads()

    if not raw_workloads:
        raise ValueError(
            "No faculty workload found.\n\n"
            "Please assign at least one workload before generating."
        )

    workloads = []
    cohort_info = {}
    class_totals = {}
    class_departments = _get_class_departments()

    for row in raw_workloads:

        (
            workload_id,
            faculty_id,
            class_id,
            subject_id,
            priority,
            periods_per_week,
            faculty_name,
            class_name,
            department,
            class_total_semesters,
            academic_year,
            subject_code,
            subject_name,
            workload_semester,
            class2_id,
            class2_name,
            class2_semester_raw,
            class2_academic_year,
            class3_id,
            class3_name,
            class3_semester_raw,
            class3_academic_year,
            class4_id,
            class4_name,
            class4_semester_raw,
            class4_academic_year
        ) = row

        periods_per_week = int(
            periods_per_week
        )

        if periods_per_week <= 0:
            raise ValueError(
                f"Invalid periods/week:\n"
                f"{subject_name}\n"
                f"{class_name}"
            )

        semester = _semester_number(
            workload_semester
        )

        if semester <= 0:
            raise ValueError(
                f"Unable to determine the actual semester for:\n"
                f"{class_name} - {subject_name}\n\n"
                "Please assign this workload to a specific semester."
            )

        cohort_id = _cohort_key(
            class_id,
            semester
        )

        class_members = [{
            "class_id": class_id, "class_name": class_name,
            "semester": semester, "academic_year": academic_year,
            "department": department, "cohort_id": cohort_id,
        }]
        for extra_id, extra_name, extra_semester_raw, extra_academic_year in (
            (class2_id, class2_name, class2_semester_raw, class2_academic_year),
            (class3_id, class3_name, class3_semester_raw, class3_academic_year),
            (class4_id, class4_name, class4_semester_raw, class4_academic_year),
        ):
            if extra_id is None:
                continue
            extra_semester = _semester_number(extra_semester_raw)
            if extra_semester <= 0:
                raise ValueError(f"Unable to determine the semester for combined class {extra_name}.")
            extra_cohort = _cohort_key(extra_id, extra_semester)
            if any(member["cohort_id"] == extra_cohort for member in class_members):
                continue
            class_members.append({
                "class_id": extra_id, "class_name": extra_name,
                "semester": extra_semester, "academic_year": extra_academic_year,
                "department": class_departments.get(extra_id, ""),
                "cohort_id": extra_cohort,
            })
        combined_classes = class_members[1:]

        workload = {
            "workload_id": workload_id,
            "faculty_id": faculty_id,
            "class_id": class_id,
            "cohort_id": cohort_id,
            "subject_id": subject_id,
            "priority": priority,
            "periods_per_week": periods_per_week,
            "faculty_name": faculty_name,
            "class_name": class_name,
            "department": department,
            "semester": semester,
            "academic_year": academic_year,
            "subject_code": subject_code,
            "subject_name": subject_name,
            "class2_id": combined_classes[0]["class_id"] if combined_classes else None,
            "class2_name": combined_classes[0]["class_name"] if combined_classes else None,
            "class2_semester": combined_classes[0]["semester"] if combined_classes else None,
            "class2_cohort_id": combined_classes[0]["cohort_id"] if combined_classes else None,
            "combined_classes": combined_classes,
            "is_lab": bool(re.search(r"\blab\b", str(subject_name or ""), re.IGNORECASE))
        }

        workloads.append(
            workload
        )

        for member in class_members:
            member_cohort = member["cohort_id"]
            if member_cohort not in cohort_info:
                cohort_info[member_cohort] = {
                    "class_id": member["class_id"],
                    "class_name": member["class_name"],
                    "department": member["department"],
                    "semester": member["semester"],
                    "academic_year": member["academic_year"],
                    "study_year": _study_year(member["semester"])
                }
            class_totals[member_cohort] = class_totals.get(member_cohort, 0) + periods_per_week

    # --------------------------------------------------------
    # Only OVER-capacity workload is invalid.
    # Low workload is intentionally accepted.
    # --------------------------------------------------------

    invalid = []

    for cohort_id, info in cohort_info.items():

        total = class_totals.get(
            cohort_id,
            0
        )

        required = _required_teaching_periods(
            info["semester"]
        )

        if total > required:
            invalid.append(
                (
                    info["class_name"],
                    info["semester"],
                    total,
                    required
                )
            )

    if invalid:

        details = "\n".join(
            f"• {class_name} - Semester {semester}: "
            f"{total} periods assigned "
            f"(maximum: {required})"
            for class_name, semester, total, required
            in invalid
        )

        raise ValueError(
            "Some workloads exceed the available timetable capacity.\n\n"
            f"{details}\n\n"
            "Please reduce the periods/week for those workloads."
        )

    tasks = _build_tasks(
        workloads,
        cohort_info
    )

    if not tasks:
        raise ValueError(
            "No valid workload periods are available for generation."
        )

    # --------------------------------------------------------
    # Faculty total capacity.
    # --------------------------------------------------------

    faculty_totals = {}
    faculty_names = {}

    for task in tasks:

        faculty_id = task["faculty_id"]

        faculty_totals[faculty_id] = (
            faculty_totals.get(
                faculty_id,
                0
            )
            + 1
        )

        faculty_names[faculty_id] = task[
            "faculty_name"
        ]

    overloaded = [
        f"• {faculty_names[faculty_id]}: {total} periods"
        for faculty_id, total in faculty_totals.items()
        if total > TOTAL_SLOTS_PER_CLASS
    ]

    if overloaded:
        raise ValueError(
            "Faculty workload conflict detected.\n\n"
            "The following faculty members have more than "
            "30 assigned periods:\n\n"
            + "\n".join(overloaded)
        )

    # --------------------------------------------------------
    # Generate.
    # --------------------------------------------------------

    # Random + All Classes uses a separate lightweight randomized solver.
    # It performs multiple cheap restarts internally so a single unlucky
    # class/faculty ordering cannot make the full generation fail.
    if mode == "random":
        result = _generate_random_robust(
            tasks,
            cohort_info,
            max_restarts=max(20, min(80, max_attempts)),
            return_free_days=True,
        )

        if result is not None:
            timetable, free_days = result
            _save_timetable(
                timetable,
                free_days=free_days,
                cohort_info=cohort_info,
            )
            return True

        raise ValueError(
            "Unable to generate the timetable in Random mode.\n\n"
            "The workload may contain hard faculty/class scheduling conflicts.\n"
            "Please review overlapping faculty assignments or workload periods."
        )

    # Efficient mode first uses the same fast constraint-aware constructive
    # solver as Random mode, but with deterministic scoring/free-day order.
    # This avoids the deep-backtracking timeout on dense faculty workloads.
    if mode == "efficient":
        result = _generate_random_robust(
            tasks,
            cohort_info,
            max_restarts=min(80, max_attempts),
            mode="efficient",
            return_free_days=True,
        )

        if result is not None:
            timetable, free_days = result
            _save_timetable(
                timetable,
                free_days=free_days,
                cohort_info=cohort_info,
            )
            return True

    for attempt in range(
        1,
        max_attempts + 1
    ):

        free_days = _assign_free_days(
            cohort_info,
            randomized=False
        )

        if free_days is None:
            continue

        timetable = _generate_once(
            tasks,
            cohort_info,
            free_days,
            mode=mode
        )

        if timetable is None:
            continue

        # Combined workload occurrences create one row per class.
        expected_entries = sum(
            1 + len(task.get("combined_classes", []))
            for task in tasks
        )
        if len(timetable) != expected_entries:
            continue

        if not _validate_schedule(
            timetable,
            cohort_info,
            free_days
        ):
            continue

        _save_timetable(
            timetable,
            free_days=free_days,
            cohort_info=cohort_info,
        )

        return True

    raise ValueError(
        "Unable to generate the timetable after "
        f"{max_attempts} attempts.\n\n"
        "The entered workload may be causing faculty conflicts.\n"
        "Try changing faculty assignments or reducing overlapping workloads."
    )

def get_all_timetable():
    """
    Returns all generated timetable entries.
    """

    create_timetable_table()

    conn = get_connection()

    try:

        cursor = conn.execute(
            """
            SELECT
                t.id,
                t.day_order,
                t.period,

                t.class_id,
                c.class_name,

                t.subject_id,
                s.subject_code,
                s.subject_name,

                t.faculty_id,
                f.name AS faculty_name,

                t.semester AS timetable_semester

            FROM timetable t

            INNER JOIN classes c
                ON t.class_id = c.id

            INNER JOIN subjects s
                ON t.subject_id = s.id

            INNER JOIN faculty f
                ON t.faculty_id = f.id

            ORDER BY
                t.class_id,
                t.day_order,
                t.period
            """
        )

        return cursor.fetchall()

    finally:
        conn.close()


# ============================================================
# PT DAY METADATA
# ============================================================

def create_pt_day_table():
    """Create persistent PT-day metadata used by the timetable viewer.

    A timetable cell being empty does not by itself mean PT because a class
    may have fewer than 29 entered periods. The generator therefore stores
    the actual reserved PT day explicitly.
    """
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS timetable_pt_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department TEXT NOT NULL,
                study_year INTEGER NOT NULL,
                day_order INTEGER NOT NULL,
                UNIQUE(department, study_year)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def get_pt_day_for_class(class_id, semester):
    """Return the actual reserved PT day for a class/semester.

    Semester 1 has no PT day. Semester 2+ uses the stored
    Department + Study Year PT group.
    """
    sem = _semester_number(semester)
    if sem < 2 or not class_id:
        return None

    create_pt_day_table()
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT p.day_order
            FROM timetable_pt_days p
            INNER JOIN classes c
                ON LOWER(TRIM(p.department)) = LOWER(TRIM(c.department))
            WHERE c.id = ?
              AND p.study_year = ?
            LIMIT 1
            """,
            (class_id, _study_year(sem)),
        ).fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


# ============================================================
# GET TIMETABLE BY CLASS
# ============================================================

def get_timetable_by_class(
    class_id
):
    """
    Returns timetable for one class.

    The View Timetable UI can use this to switch
    between classes.
    """

    create_timetable_table()

    conn = get_connection()

    try:

        cursor = conn.execute(
            """
            SELECT
                t.day_order,
                t.period,

                c.class_name,

                s.subject_code,
                s.subject_name,

                f.name AS faculty_name,
                c.semester AS class_semester,
                s.semester AS subject_semester,

                t.semester AS timetable_semester

            FROM timetable t

            INNER JOIN classes c
                ON t.class_id = c.id

            INNER JOIN subjects s
                ON t.subject_id = s.id

            INNER JOIN faculty f
                ON t.faculty_id = f.id

            WHERE t.class_id = ?

            ORDER BY
                t.day_order,
                t.period
            """,
            (
                class_id,
            )
        )

        return cursor.fetchall()

    finally:
        conn.close()


# ============================================================
# GET TIMETABLE BY FACULTY
# ============================================================

def get_timetable_by_faculty(
    faculty_id
):
    """Return a faculty timetable with combined class names grouped per slot."""
    create_timetable_table()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT
                t.day_order,
                t.period,
                f.name AS faculty_name,
                GROUP_CONCAT(c.class_name, ' + ') AS class_name,
                s.subject_code,
                s.subject_name,
                MIN(c.semester) AS class_semester,
                s.semester AS subject_semester,
                t.semester AS timetable_semester,
                MAX(cr.room_number) AS room_number
            FROM timetable t
            INNER JOIN classes c ON t.class_id = c.id
            INNER JOIN subjects s ON t.subject_id = s.id
            INNER JOIN faculty f ON t.faculty_id = f.id
            LEFT JOIN classrooms cr ON t.classroom_id = cr.id
            WHERE t.faculty_id = ?
            GROUP BY
                t.day_order,
                t.period,
                t.faculty_id,
                t.subject_id,
                t.semester,
                s.semester
            ORDER BY t.day_order, t.period
            """,
            (faculty_id,)
        )
        return cursor.fetchall()
    finally:
        conn.close()


# ============================================================
# CLEAR TIMETABLE
# ============================================================

def clear_timetable():
    """
    Clears the currently generated timetable.
    """

    create_timetable_table()

    conn = get_connection()

    try:

        conn.execute(
            "DELETE FROM timetable"
        )

        conn.commit()

        return True

    except sqlite3.Error:

        conn.rollback()

        return False

    finally:
        conn.close()


# ============================================================
# CREATE TABLE ON IMPORT
# ============================================================

create_timetable_table()

# ============================================================
# GENERATE FOR SINGLE CLASS
# ============================================================


def generate_timetable_for_class(
    target_class_id,
    max_attempts=300,
    mode="efficient"
):
    """
    Generate/regenerate the selected database class from the workload
    that has actually been entered.

    Partial workload is allowed.

    Other classes remain untouched, and their already-generated faculty
    slots are treated as hard constraints.
    """
    create_workload_table()
    create_timetable_table()

    raw_workloads = _get_workloads(
        target_class_id=target_class_id
    )

    if not raw_workloads:
        raise ValueError(
            "No faculty workload found for the selected class.\n\n"
            "Please assign at least one workload for this class."
        )

    workloads = []
    cohort_info = {}
    class_totals = {}
    class_departments = _get_class_departments()

    for row in raw_workloads:

        (
            workload_id,
            faculty_id,
            class_id,
            subject_id,
            priority,
            periods_per_week,
            faculty_name,
            class_name,
            department,
            class_total_semesters,
            academic_year,
            subject_code,
            subject_name,
            workload_semester,
            class2_id,
            class2_name,
            class2_semester_raw,
            class2_academic_year,
            class3_id,
            class3_name,
            class3_semester_raw,
            class3_academic_year,
            class4_id,
            class4_name,
            class4_semester_raw,
            class4_academic_year
        ) = row

        periods_per_week = int(
            periods_per_week
        )

        if periods_per_week <= 0:
            raise ValueError(
                f"Invalid periods/week for subject "
                f"{subject_name}"
            )

        semester = _semester_number(
            workload_semester
        )

        if semester <= 0:
            raise ValueError(
                f"Unable to determine the actual semester for "
                f"{class_name} - {subject_name}."
            )

        cohort_id = _cohort_key(
            class_id,
            semester
        )

        class_members = [{
            "class_id": class_id, "class_name": class_name,
            "semester": semester, "academic_year": academic_year,
            "department": department, "cohort_id": cohort_id,
        }]
        for extra_id, extra_name, extra_semester_raw, extra_academic_year in (
            (class2_id, class2_name, class2_semester_raw, class2_academic_year),
            (class3_id, class3_name, class3_semester_raw, class3_academic_year),
            (class4_id, class4_name, class4_semester_raw, class4_academic_year),
        ):
            if extra_id is None:
                continue
            extra_semester = _semester_number(extra_semester_raw)
            if extra_semester <= 0:
                raise ValueError(f"Unable to determine the semester for combined class {extra_name}.")
            extra_cohort = _cohort_key(extra_id, extra_semester)
            if any(member["cohort_id"] == extra_cohort for member in class_members):
                continue
            class_members.append({
                "class_id": extra_id, "class_name": extra_name,
                "semester": extra_semester, "academic_year": extra_academic_year,
                "department": class_departments.get(extra_id, ""),
                "cohort_id": extra_cohort,
            })
        combined_classes = class_members[1:]

        workload = {
            "workload_id": workload_id,
            "faculty_id": faculty_id,
            "class_id": class_id,
            "cohort_id": cohort_id,
            "subject_id": subject_id,
            "priority": priority,
            "periods_per_week": periods_per_week,
            "faculty_name": faculty_name,
            "class_name": class_name,
            "department": department,
            "semester": semester,
            "academic_year": academic_year,
            "subject_code": subject_code,
            "subject_name": subject_name,
            "class2_id": combined_classes[0]["class_id"] if combined_classes else None,
            "class2_name": combined_classes[0]["class_name"] if combined_classes else None,
            "class2_semester": combined_classes[0]["semester"] if combined_classes else None,
            "class2_cohort_id": combined_classes[0]["cohort_id"] if combined_classes else None,
            "combined_classes": combined_classes,
            "is_lab": bool(re.search(r"\blab\b", str(subject_name or ""), re.IGNORECASE))
        }

        workloads.append(
            workload
        )

        for member in class_members:
            member_cohort = member["cohort_id"]
            if member_cohort not in cohort_info:
                cohort_info[member_cohort] = {
                    "class_id": member["class_id"],
                    "class_name": member["class_name"],
                    "department": member["department"],
                    "semester": member["semester"],
                    "academic_year": member["academic_year"],
                    "study_year": _study_year(member["semester"])
                }
            class_totals[member_cohort] = class_totals.get(member_cohort, 0) + periods_per_week

    # --------------------------------------------------------
    # Reject only over-capacity workload.
    # --------------------------------------------------------

    invalid = []

    for cohort_id, info in cohort_info.items():

        total = class_totals.get(
            cohort_id,
            0
        )

        required = _required_teaching_periods(
            info["semester"]
        )

        if total > required:
            invalid.append(
                (
                    info["class_name"],
                    info["semester"],
                    total,
                    required
                )
            )

    if invalid:

        details = "\n".join(
            f"• {class_name} - Semester {semester}: "
            f"{total} periods assigned "
            f"(maximum: {required})"
            for class_name, semester, total, required
            in invalid
        )

        raise ValueError(
            "The selected class has workload above its capacity.\n\n"
            f"{details}\n\n"
            "Please reduce the periods/week."
        )

    tasks = _build_tasks(
        workloads,
        cohort_info
    )

    if not tasks:
        raise ValueError(
            "No valid workload periods are available for generation."
        )

    # --------------------------------------------------------
    # Existing timetable outside this class.
    # --------------------------------------------------------

    conn = get_connection()

    try:

        cursor = conn.execute(
            """
            SELECT
                t.day_order,
                t.period,
                t.faculty_id,
                t.class_id,
                t.semester,
                c.class_name
            FROM timetable t
            INNER JOIN classes c
                ON t.class_id = c.id
            WHERE t.class_id != ?
            """,
            (target_class_id,)
        )

        existing_rows = cursor.fetchall()

    finally:
        conn.close()

    existing_faculty_busy = {
        (
            row[0],
            row[1],
            row[2]
        )
        for row in existing_rows
    }

    existing_class_busy = {}
    for (
        day_order,
        period,
        faculty_id,
        class_id,
        semester,
        class_name
    ) in existing_rows:
        cohort = _cohort_key(
            class_id,
            _semester_number(semester)
        )
        existing_class_busy.setdefault(
            cohort,
            set()
        ).add((day_order, period))

    # --------------------------------------------------------
    # Existing PT days by department + study year.
    # --------------------------------------------------------

    reserved_free_days_by_group = {}
    other_cohort_slots = {}
    existing_class_departments = _get_class_departments(
        [row[3] for row in existing_rows]
    )

    for (
        day_order,
        period,
        faculty_id,
        class_id,
        semester,
        class_name
    ) in existing_rows:

        sem = _semester_number(semester)
        if not _has_free_period(sem):
            continue

        cohort = _cohort_key(class_id, sem)
        other_cohort_slots.setdefault(cohort, set()).add((day_order, period))

    # A fully generated semester-2+ cohort has exactly one blank PT day.
    # Groups that contain multiple existing cohorts must agree on that day.
    inferred_group_days = defaultdict(set)
    for cohort, slots in other_cohort_slots.items():
        sem = cohort[1]
        p5_used = {day for day, period in slots if period == FREE_PERIOD}
        missing_days = set(range(1, DAY_ORDERS + 1)) - p5_used
        if len(missing_days) != 1:
            continue

        class_id = cohort[0]
        info = {
            "department": existing_class_departments.get(class_id, ""),
            "semester": sem,
            "study_year": _study_year(sem),
        }
        inferred_group_days[_free_day_group(info)].update(missing_days)

    for group_key, days in inferred_group_days.items():
        if len(days) > 1:
            raise ValueError(
                "Existing PT schedule conflict detected.\n\n"
                f"The department/year group {group_key} has multiple PT days: "
                f"{sorted(days)}.\n\n"
                "Use All Classes to regenerate the timetable so the PT day is synchronized."
            )
        reserved_free_days_by_group[group_key] = set(days)

    # --------------------------------------------------------
    # Fast faculty-capacity sanity check. This avoids a long 300-attempt
    # search when the selected class is mathematically impossible to fit
    # around already-generated classes.
    # --------------------------------------------------------
    faculty_target_counts = Counter(
        task["faculty_id"]
        for task in tasks
    )
    faculty_existing_counts = Counter(
        faculty_id
        for _, _, faculty_id in existing_faculty_busy
    )
    faculty_name_by_id = {
        task["faculty_id"]: task.get("faculty_name", str(task["faculty_id"]))
        for task in tasks
    }
    faculty_over_capacity = []
    for faculty_id, target_count in faculty_target_counts.items():
        existing_count = faculty_existing_counts.get(faculty_id, 0)
        total_needed = existing_count + target_count
        if total_needed > TOTAL_SLOTS_PER_CLASS:
            faculty_over_capacity.append(
                f"• {faculty_name_by_id[faculty_id]}: {total_needed} periods total "
                f"({existing_count} already generated + {target_count} selected)"
            )

    if faculty_over_capacity:
        raise ValueError(
            "Faculty workload conflict detected before generation.\n\n"
            "These faculty members would exceed the 30-slot weekly limit "
            "while keeping the other generated classes unchanged:\n\n"
            + "\n".join(faculty_over_capacity)
            + "\n\n"
            "Use All Classes to regenerate the complete timetable, or "
            "reduce/reassign those faculty workloads."
        )

    # --------------------------------------------------------
    # Generate selected class.
    # --------------------------------------------------------

    for attempt in range(
        1,
        max_attempts + 1
    ):

        free_days = _assign_free_days(
            cohort_info,
            randomized=(mode == "random"),
            reserved_free_days_by_group=(
                reserved_free_days_by_group
            )
        )

        if free_days is None:
            continue

        timetable = _generate_once(
            tasks,
            cohort_info,
            free_days,
            mode=mode,
            reserved_faculty_busy=existing_faculty_busy,
            reserved_class_busy=existing_class_busy
        )

        if timetable is None:
            # Constructive fallback: keep all hard constraints but avoid deep
            # backtracking when the selected class is otherwise schedulable.
            fallback = _generate_random_robust(
                tasks,
                cohort_info,
                max_restarts=min(40, max_attempts),
                free_days_override=free_days,
                reserved_faculty_busy=existing_faculty_busy,
                reserved_class_busy={
                    key: set(value)
                    for key, value in existing_class_busy.items()
                },
                mode=mode
            )
            if fallback is None:
                continue
            timetable = fallback

        expected_entries = sum(
            1 + len(task.get("combined_classes", []))
            for task in tasks
        )
        if len(timetable) != expected_entries:
            continue

        if not _validate_schedule(
            timetable,
            cohort_info,
            free_days,
            reserved_free_days_by_group=(
                reserved_free_days_by_group
            )
        ):
            continue

        _save_timetable(
            timetable,
            target_class_id=target_class_id,
            free_days=free_days,
            cohort_info=cohort_info,
        )

        return True

    cname = next(
        iter(cohort_info.values())
    )["class_name"]

    raise ValueError(
        f"Unable to generate schedule for '{cname}' "
        f"after {max_attempts} attempts.\n\n"
        "The entered workload may be causing faculty conflicts "
        "with other already-generated classes."
    )

