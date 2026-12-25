"""
Generate Timetable Window & Embedded Widget in PySide6.

Partial workload generation:
- Full workload is NOT mandatory.
- Before generation, classes with low workload are shown.
- User can Continue and generate using only entered workloads.
- Remaining timetable cells stay empty.
"""

import sys
import random
import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QRadioButton,
    QButtonGroup,
    QMessageBox,
    QFrame,
    QScrollArea,
    QProgressBar
)

from database.database import get_all_classes, get_connection
from database.workload import get_all_workloads
from database.generator import (
    generate_timetable,
    get_all_timetable,
    get_workload_gaps
)


class GenerateTimetableWindow(QWidget):

    def __init__(
        self,
        parent=None,
        container=None,
        navigate=None
    ):
        super().__init__(
            container if container else parent
        )

        self.parent_window = parent
        self.embedded = container is not None
        self.navigate = navigate

        self.classes_data = []
        self.selected_class_id = None

        if not self.embedded:
            self.setWindowTitle(
                "Generate Timetable - "
                "Smart Academic Timetable Generation and Scheduling"
            )
            self.resize(1050, 700)
            self.setMinimumSize(900, 600)

        self.setup_ui()
        self.load_classes_dropdown()
        self.load_workload_summary()

        if container:
            container_layout = container.layout()

            if container_layout:
                container_layout.addWidget(self)

    # =====================================================
    # UI
    # =====================================================

    def setup_ui(self):

        root_layout = QVBoxLayout(self)

        root_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        root_layout.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)

        root_layout.addWidget(
            scroll
        )

        scroll_content = QWidget()
        scroll_content.setObjectName(
            "ScrollContent"
        )
        scroll_content.setMinimumWidth(
            850
        )

        scroll.setWidget(
            scroll_content
        )

        main_layout = QVBoxLayout(
            scroll_content
        )

        main_layout.setContentsMargins(
            30,
            25,
            30,
            30
        )

        main_layout.setSpacing(
            20
        )

        # =================================================
        # HEADER
        # =================================================

        header_card = QFrame()
        header_card.setObjectName(
            "Card"
        )

        header_layout = QHBoxLayout(
            header_card
        )

        header_layout.setContentsMargins(
            25,
            18,
            25,
            18
        )

        title_box = QVBoxLayout()
        title_box.setSpacing(4)

        lbl_title = QLabel(
            "Generate Timetable"
        )
        lbl_title.setObjectName(
            "Heading"
        )

        lbl_sub = QLabel(
            "Generate using the workload that has been entered"
        )
        lbl_sub.setObjectName(
            "Secondary"
        )

        title_box.addWidget(
            lbl_title
        )
        title_box.addWidget(
            lbl_sub
        )

        header_layout.addLayout(
            title_box
        )

        header_layout.addStretch()

        self.btn_view_tt = QPushButton(
            "View Timetable"
        )

        self.btn_view_tt.setProperty(
            "btnStyle",
            "secondary"
        )

        self.btn_view_tt.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_view_tt.clicked.connect(
            self.go_to_view_timetable
        )

        header_layout.addWidget(
            self.btn_view_tt
        )

        main_layout.addWidget(
            header_card
        )

        # =================================================
        # SCOPE & MODE
        # =================================================

        scope_card = QFrame()
        scope_card.setObjectName(
            "Card"
        )

        scope_layout = QVBoxLayout(
            scope_card
        )

        scope_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        scope_layout.setSpacing(
            14
        )

        lbl_scope_title = QLabel(
            "1. Scope & Mode"
        )

        lbl_scope_title.setObjectName(
            "Subheading"
        )

        scope_layout.addWidget(
            lbl_scope_title
        )

        lbl_scope_type = QLabel(
            "Scope:"
        )

        lbl_scope_type.setObjectName(
            "FormLabel"
        )

        scope_layout.addWidget(
            lbl_scope_type
        )

        scope_opts_layout = QHBoxLayout()
        scope_opts_layout.setSpacing(
            25
        )

        self.radio_all = QRadioButton(
            "All Classes"
        )

        self.radio_all.setChecked(
            True
        )

        self.radio_all.toggled.connect(
            self.on_scope_changed
        )

        self.radio_single = QRadioButton(
            "Single Class"
        )

        self.radio_single.toggled.connect(
            self.on_scope_changed
        )

        self.scope_group = QButtonGroup(
            self
        )

        self.scope_group.addButton(
            self.radio_all
        )

        self.scope_group.addButton(
            self.radio_single
        )

        scope_opts_layout.addWidget(
            self.radio_all
        )

        scope_opts_layout.addWidget(
            self.radio_single
        )

        scope_opts_layout.addStretch()

        scope_layout.addLayout(
            scope_opts_layout
        )

        # -------------------------------------------------
        # CLASS SELECTOR
        # -------------------------------------------------

        self.class_select_container = QWidget()

        cls_sel_layout = QHBoxLayout(
            self.class_select_container
        )

        cls_sel_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        lbl_tgt = QLabel(
            "Class:"
        )

        lbl_tgt.setObjectName(
            "FormLabel"
        )

        cls_sel_layout.addWidget(
            lbl_tgt
        )

        self.class_combo = QComboBox()

        self.class_combo.setMinimumWidth(
            300
        )

        self.class_combo.currentIndexChanged.connect(
            self.on_class_combo_changed
        )

        cls_sel_layout.addWidget(
            self.class_combo
        )

        cls_sel_layout.addStretch()

        self.class_select_container.setVisible(
            False
        )

        scope_layout.addWidget(
            self.class_select_container
        )

        # -------------------------------------------------
        # MODE
        # -------------------------------------------------

        lbl_mode_type = QLabel(
            "Mode:"
        )

        lbl_mode_type.setObjectName(
            "FormLabel"
        )

        scope_layout.addWidget(
            lbl_mode_type
        )

        mode_opts_layout = QHBoxLayout()

        mode_opts_layout.setSpacing(
            25
        )

        self.radio_efficient = QRadioButton(
            "Efficient (Balanced)"
        )

        self.radio_efficient.setChecked(
            True
        )

        self.radio_random = QRadioButton(
            "Random"
        )

        self.mode_group = QButtonGroup(
            self
        )

        self.mode_group.addButton(
            self.radio_efficient
        )

        self.mode_group.addButton(
            self.radio_random
        )

        mode_opts_layout.addWidget(
            self.radio_efficient
        )

        mode_opts_layout.addWidget(
            self.radio_random
        )

        mode_opts_layout.addStretch()

        scope_layout.addLayout(
            mode_opts_layout
        )

        main_layout.addWidget(
            scope_card
        )

        # =================================================
        # WORKLOAD STATS
        # =================================================

        stats_card = QFrame()
        stats_card.setObjectName(
            "Card"
        )

        stats_layout = QVBoxLayout(
            stats_card
        )

        stats_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        stats_layout.setSpacing(
            15
        )

        lbl_stats_title = QLabel(
            "2. Workloads"
        )

        lbl_stats_title.setObjectName(
            "Subheading"
        )

        stats_layout.addWidget(
            lbl_stats_title
        )

        grid_stats = QGridLayout()
        grid_stats.setSpacing(
            15
        )

        for col in range(3):
            grid_stats.setColumnStretch(
                col,
                1
            )

        self.stat_workloads = self.create_metric_card(
            "Workloads",
            "0",
            0,
            0,
            grid_stats
        )

        self.stat_generated = self.create_metric_card(
            "Generated",
            "0",
            0,
            1,
            grid_stats
        )

        self.stat_periods = self.create_metric_card(
            "Entered Periods",
            "0",
            0,
            2,
            grid_stats
        )

        stats_layout.addLayout(
            grid_stats
        )

        self.status_label = QLabel(
            "Checking workloads..."
        )

        self.status_label.setObjectName(
            "NoticeText"
        )

        self.status_label.setStyleSheet(
            "font-weight: 600; margin-top: 5px;"
        )

        stats_layout.addWidget(
            self.status_label
        )

        main_layout.addWidget(
            stats_card
        )

        # =================================================
        # GENERATE
        # =================================================

        exec_card = QFrame()
        exec_card.setObjectName(
            "Card"
        )

        exec_layout = QVBoxLayout(
            exec_card
        )

        exec_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        exec_layout.setSpacing(
            15
        )

        lbl_exec_title = QLabel(
            "3. Generate"
        )

        lbl_exec_title.setObjectName(
            "Subheading"
        )

        exec_layout.addWidget(
            lbl_exec_title
        )

        self.progress_bar = QProgressBar()

        self.progress_bar.setRange(
            0,
            100
        )

        self.progress_bar.setValue(
            0
        )

        self.progress_bar.setFixedHeight(
            20
        )

        exec_layout.addWidget(
            self.progress_bar
        )

        btn_action_layout = QHBoxLayout()

        btn_action_layout.setSpacing(
            12
        )

        self.btn_generate = QPushButton(
            "Generate"
        )

        self.btn_generate.setProperty(
            "btnStyle",
            "primary"
        )

        self.btn_generate.setMinimumHeight(
            42
        )

        self.btn_generate.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_generate.clicked.connect(
            self.generate
        )

        btn_action_layout.addWidget(
            self.btn_generate
        )

        self.btn_refresh = QPushButton(
            "Refresh"
        )

        self.btn_refresh.setProperty(
            "btnStyle",
            "secondary"
        )

        self.btn_refresh.setMinimumHeight(
            42
        )

        self.btn_refresh.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_refresh.clicked.connect(
            self.load_workload_summary
        )

        btn_action_layout.addWidget(
            self.btn_refresh
        )

        btn_action_layout.addStretch()

        exec_layout.addLayout(
            btn_action_layout
        )

        main_layout.addWidget(
            exec_card
        )

        main_layout.addStretch()

    # =====================================================
    # METRIC CARD
    # =====================================================

    def create_metric_card(
        self,
        title,
        initial_val,
        row,
        col,
        grid_layout
    ):

        card = QFrame()
        card.setObjectName(
            "MetricCard"
        )

        layout = QVBoxLayout(
            card
        )

        layout.setContentsMargins(
            15,
            12,
            15,
            12
        )

        layout.setSpacing(
            4
        )

        lbl_v = QLabel(
            initial_val
        )

        lbl_v.setObjectName(
            "MetricValue"
        )

        lbl_t = QLabel(
            title
        )

        lbl_t.setObjectName(
            "MetricLabel"
        )

        layout.addWidget(
            lbl_v
        )

        layout.addWidget(
            lbl_t
        )

        grid_layout.addWidget(
            card,
            row,
            col
        )

        return lbl_v

    # =====================================================
    # CLASSES
    # =====================================================

    def load_classes_dropdown(self):

        self.classes_data = (
            get_all_classes() or []
        )

        self.class_combo.clear()

        for c in self.classes_data:

            cid = c[0]

            cname = (
                c[1]
                if len(c) > 1
                else ""
            )

            sem = (
                c[3]
                if len(c) > 3
                else ""
            )

            dept = (
                c[2]
                if len(c) > 2
                else ""
            )

            self.class_combo.addItem(
                f"{cname} "
                f"(Sem {sem}, {dept})",
                cid
            )

    # =====================================================
    # SCOPE
    # =====================================================

    def on_scope_changed(self):

        is_single = (
            self.radio_single.isChecked()
        )

        self.class_select_container.setVisible(
            is_single
        )

        if (
            is_single
            and self.class_combo.count() > 0
        ):

            self.selected_class_id = (
                self.class_combo.currentData()
            )

        else:

            self.selected_class_id = None

        self.load_workload_summary()

    def on_class_combo_changed(self):

        if self.radio_single.isChecked():

            self.selected_class_id = (
                self.class_combo.currentData()
            )

            self.load_workload_summary()

    # =====================================================
    # WORKLOAD SUMMARY
    # =====================================================

    def _get_current_workloads(self):

        workloads = (
            get_all_workloads() or []
        )

        if self.selected_class_id is None:
            return workloads

        return [
            w
            for w in workloads
            if (
                len(w) > 4
                and w[4] == self.selected_class_id
            )
            or (
                len(w) > 2
                and w[2] == self.selected_class_id
            )
            or any(
                len(w) > index and w[index] == self.selected_class_id
                for index in (18, 20)
            )
        ]

    def load_workload_summary(self):

        try:

            workloads = (
                self._get_current_workloads()
            )

            total = len(
                workloads
            )

            total_periods = 0

            for row in workloads:

                if (
                    len(row) > 13
                    and str(row[13]).isdigit()
                ):

                    total_periods += int(
                        row[13]
                    )

            # ---------------------------------------------
            # Generated slot count
            # ---------------------------------------------

            from database.database import get_connection

            conn = get_connection()

            try:

                c = conn.cursor()

                if self.selected_class_id:

                    c.execute(
                        """
                        SELECT COUNT(*)
                        FROM timetable
                        WHERE class_id = ?
                        """,
                        (
                            self.selected_class_id,
                        )
                    )

                else:

                    c.execute(
                        """
                        SELECT COUNT(*)
                        FROM timetable
                        """
                    )

                gen_count = (
                    c.fetchone()[0]
                    or 0
                )

            finally:

                conn.close()

            self.stat_workloads.setText(
                str(total)
            )

            self.stat_generated.setText(
                str(gen_count)
            )

            self.stat_periods.setText(
                str(total_periods)
            )

            # ---------------------------------------------
            # IMPORTANT:
            # Partial workload is allowed.
            # ---------------------------------------------

            if total == 0:

                self.status_label.setText(
                    "No workload entered yet. "
                    "Add at least one workload to generate."
                )

                self.btn_generate.setEnabled(
                    False
                )

            else:

                gaps = get_workload_gaps(
                    target_class_id=self.selected_class_id
                )

                low_count = len(
                    gaps
                )

                if low_count:

                    self.status_label.setText(
                        f"{total} workload(s) ready "
                        f"({total_periods} entered periods). "
                        f"{low_count} class/semester workload(s) "
                        "are below full capacity."
                    )

                else:

                    self.status_label.setText(
                        f"{total} workload(s) ready "
                        f"({total_periods} periods)."
                    )

                # NEVER disable generation merely because
                # workload is incomplete.
                self.btn_generate.setEnabled(
                    True
                )

        except Exception as error:

            self.status_label.setText(
                f"Error loading workloads: {error}"
            )

            self.btn_generate.setEnabled(
                False
            )

    def load_data(self):
        self.load_workload_summary()

    # =====================================================
    # LOW WORKLOAD WARNING - POPUP 1
    # =====================================================

    def show_low_workload_popup(self, gaps):
        """
        First warning shown when one or more class/semester cohorts
        have fewer entered teaching periods than their required capacity.

        YES:
            Continue to the second permission dialog.

        NO:
            Stop generation without changing workload.
        """
        if not gaps:
            return True

        lines = []

        for gap in gaps:
            class_name = gap.get("class_name", "Class")
            semester = gap.get("semester", "")
            assigned = int(gap.get("assigned", 0) or 0)
            required = int(gap.get("required", 0) or 0)
            remaining = int(gap.get("remaining", 0) or 0)

            lines.append(
                f"• {class_name} - Semester {semester}: "
                f"{assigned} / {required} periods "
                f"(missing {remaining})"
            )

        message = (
            "The entered workload is lower than the required timetable capacity.\n\n"
            + "\n".join(lines)
            + "\n\n"
            "If you continue without increasing the workload, the missing "
            "periods will appear as FREE PERIOD/PT in the generated timetable.\n\n"
            "Do you want to continue?"
        )

        result = QMessageBox.question(
            self,
            "Incomplete Workload",
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )

        return result == QMessageBox.StandardButton.Yes

    # =====================================================
    # SEMESTER NORMALIZATION
    # =====================================================

    @staticmethod
    def _normalize_semester(value):
        if value is None:
            return None

        raw = str(value).strip()
        if not raw:
            return None

        if raw.isdigit():
            return int(raw)

        numeric = re.search(r"\b(\d{1,2})\b", raw)
        if numeric:
            return int(numeric.group(1))

        roman = re.search(
            r"\b(I|II|III|IV|V|VI|VII|VIII|IX|X)\b",
            raw.upper()
        )

        if roman:
            return {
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
            }.get(roman.group(1))

        return None

    # =====================================================
    # AUTO-INCREASE EXISTING WORKLOAD
    # =====================================================

    def _auto_increase_workload(self, gaps):
        """
        Increase only EXISTING workload rows.

        Phase 1:
            Top up the lowest-loaded faculty assigned to the incomplete
            class/semester first.

        Example:
            5, 5, 5, 5, 2
                 -> 5, 5, 5, 5, 5

        Phase 2:
            If periods are still missing, randomly distribute the remaining
            periods across the existing workload rows, while respecting the
            global 30-period/week maximum for each faculty member.

        Every automatically-added period is recorded in:
            faculty_workload.software_added_periods

        The entire operation is transactional. If the requested increase
        cannot be completed safely, ALL automatic changes are rolled back.
        """
        if not gaps:
            return {
                "success": True,
                "added": 0,
                "details": []
            }

        workloads = get_all_workloads() or []
        workload_periods = {
            row[0]: int(row[13] or 0)
            for row in workloads
            if len(row) > 13
        }

        # Global faculty totals across ALL classes.
        faculty_totals = {}

        for row in workloads:
            if len(row) <= 13:
                continue

            faculty_id = row[1]

            try:
                periods = int(row[13] or 0)
            except (TypeError, ValueError):
                periods = 0

            faculty_totals[faculty_id] = (
                faculty_totals.get(faculty_id, 0)
                + periods
            )

        # Existing workload rows by class + actual semester.
        grouped = {}
        workload_cohorts = {}
        class_semesters = {
            row[0]: self._normalize_semester(row[3])
            for row in (get_all_classes() or [])
            if len(row) > 3
        }

        for row in workloads:
            if len(row) <= 14:
                continue

            primary_semester = self._normalize_semester(
                row[14]
                if row[14] not in (None, "")
                else (row[7] if len(row) > 7 else None)
            )
            members = [(row[4], primary_semester)]
            members.extend(
                (row[index], class_semesters.get(row[index]))
                for index in (16, 18, 20)
                if len(row) > index and row[index] is not None
            )
            unique_cohorts = list(dict.fromkeys(
                (class_id, semester)
                for class_id, semester in members
                if class_id is not None and semester is not None
            ))
            workload_cohorts[row[0]] = unique_cohorts
            for cohort in unique_cohorts:
                grouped.setdefault(cohort, []).append(row)

        remaining_by_cohort = {
            (gap.get("class_id"), self._normalize_semester(gap.get("semester"))): int(gap.get("remaining", 0) or 0)
            for gap in gaps
        }

        def record_workload_increment(workload_id, current_cohort):
            workload_periods[workload_id] = workload_periods.get(workload_id, 0) + 1
            for cohort in workload_cohorts.get(workload_id, []):
                if cohort in remaining_by_cohort:
                    remaining_by_cohort[cohort] = max(0, remaining_by_cohort[cohort] - 1)
            return remaining_by_cohort.get(current_cohort, 0)

        conn = get_connection()
        total_added = 0
        details = []

        try:
            for gap in gaps:
                class_id = gap.get("class_id")
                class_name = gap.get("class_name", "Class")
                semester = self._normalize_semester(
                    gap.get("semester")
                )
                cohort_key = (class_id, semester)
                remaining = remaining_by_cohort.get(cohort_key, 0)

                if remaining <= 0:
                    continue

                candidates = list(
                    grouped.get(
                        (class_id, semester),
                        []
                    )
                )

                if not candidates:
                    raise ValueError(
                        f"{class_name} - Semester {semester} has "
                        f"{remaining} missing period(s), but no existing "
                        "workload row is available for automatic increase.\n\n"
                        "Please assign at least one Faculty + Class + Subject "
                        "workload manually first."
                    )

                state = {}
                faculty_rows = {}

                for row in candidates:
                    workload_id = row[0]
                    faculty_id = row[1]

                    current_periods = workload_periods.get(workload_id, 0)

                    state[workload_id] = {
                        "faculty_id": faculty_id,
                        "periods": current_periods,
                        "name": row[3],
                        "subject_name": row[11]
                    }

                    faculty_rows.setdefault(
                        faculty_id,
                        []
                    ).append(workload_id)

                additions_by_faculty = {}

                # -------------------------------------------------
                # PHASE 1: balance the lowest-loaded staff first.
                # -------------------------------------------------
                while remaining > 0:
                    eligible_faculties = [
                        fid
                        for fid in faculty_rows
                        if faculty_totals.get(fid, 0) < 30
                    ]

                    if not eligible_faculties:
                        break

                    local_totals = {
                        fid: sum(
                            state[wid]["periods"]
                            for wid in faculty_rows[fid]
                        )
                        for fid in eligible_faculties
                    }

                    min_total = min(local_totals.values())
                    max_total = max(local_totals.values())

                    if min_total == max_total:
                        break

                    lowest_faculty_ids = [
                        fid
                        for fid in eligible_faculties
                        if local_totals[fid] == min_total
                    ]

                    faculty_id = random.choice(
                        lowest_faculty_ids
                    )

                    workload_id = random.choice(
                        faculty_rows[faculty_id]
                    )

                    state[workload_id]["periods"] += 1
                    faculty_totals[faculty_id] = (
                        faculty_totals.get(faculty_id, 0)
                        + 1
                    )

                    conn.execute(
                        """
                        UPDATE faculty_workload
                        SET
                            periods_per_week = periods_per_week + 1,
                            software_added_periods =
                                COALESCE(software_added_periods, 0) + 1
                        WHERE id = ?
                        """,
                        (workload_id,)
                    )

                    remaining = record_workload_increment(workload_id, cohort_key)
                    total_added += 1
                    additions_by_faculty[faculty_id] = (
                        additions_by_faculty.get(faculty_id, 0)
                        + 1
                    )

                # -------------------------------------------------
                # PHASE 2: random distribution of the remaining gap.
                # -------------------------------------------------
                while remaining > 0:
                    eligible_rows = []

                    for workload_id, info in state.items():
                        faculty_id = info["faculty_id"]

                        if faculty_totals.get(faculty_id, 0) < 30:
                            eligible_rows.append(workload_id)

                    if not eligible_rows:
                        break

                    workload_id = random.choice(
                        eligible_rows
                    )

                    faculty_id = state[workload_id]["faculty_id"]

                    state[workload_id]["periods"] += 1
                    faculty_totals[faculty_id] = (
                        faculty_totals.get(faculty_id, 0)
                        + 1
                    )

                    conn.execute(
                        """
                        UPDATE faculty_workload
                        SET
                            periods_per_week = periods_per_week + 1,
                            software_added_periods =
                                COALESCE(software_added_periods, 0) + 1
                        WHERE id = ?
                        """,
                        (workload_id,)
                    )

                    remaining = record_workload_increment(workload_id, cohort_key)
                    total_added += 1
                    additions_by_faculty[faculty_id] = (
                        additions_by_faculty.get(faculty_id, 0)
                        + 1
                    )

                if remaining > 0:
                    raise ValueError(
                        f"Unable to automatically fill all missing periods "
                        f"for {class_name} - Semester {semester}.\n\n"
                        f"{remaining} period(s) could not be assigned without "
                        "exceeding the 30-period weekly faculty limit.\n\n"
                        "No automatic workload changes were saved."
                    )

                for faculty_id, added in additions_by_faculty.items():
                    faculty_name = next(
                        (
                            info["name"]
                            for info in state.values()
                            if info["faculty_id"] == faculty_id
                        ),
                        "Faculty"
                    )

                    details.append({
                        "class_name": class_name,
                        "semester": semester,
                        "faculty_name": faculty_name,
                        "added": added
                    })

            conn.commit()

            return {
                "success": True,
                "added": total_added,
                "details": details
            }

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # =====================================================
    # WARNING 2 - PERMISSION TO AUTO-INCREASE
    # =====================================================

    def show_auto_increase_permission(self, gaps):
        if not gaps:
            return False, None

        lines = []

        for gap in gaps:
            lines.append(
                f"• {gap['class_name']} - Semester {gap['semester']}: "
                f"add {gap['remaining']} period(s)"
            )

        message = (
            "The workload is currently lower than the required capacity.\n\n"
            + "\n".join(lines)
            + "\n\n"
            "May I automatically increase the workload using the staff "
            "already assigned to these classes?\n\n"
            "The software will first increase the lowest-loaded staff and "
            "then randomly distribute any remaining required periods.\n\n"
            "Automatically added periods will be marked as "
            "'Software +N' in the Workload screen.\n\n"
            "Do you want to allow the software to increase the workload?"
        )

        result = QMessageBox.question(
            self,
            "Permission to Increase Workload",
            message,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )

        if result != QMessageBox.StandardButton.Yes:
            return False, None

        try:
            return True, self._auto_increase_workload(gaps)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Automatic Workload Increase Failed",
                str(error)
            )
            return False, None

    # =====================================================
    # GENERATE
    # =====================================================

    def generate(self):
        # Derive scope directly from the current radio selection.
        actual_target_class_id = (
            self.class_combo.currentData()
            if self.radio_single.isChecked()
            else None
        )
        self.selected_class_id = actual_target_class_id

        workloads = (
            get_all_workloads() or []
        ) if actual_target_class_id is None else [
            w for w in (get_all_workloads() or [])
            if (len(w) > 4 and w[4] == actual_target_class_id)
            or (len(w) > 2 and w[2] == actual_target_class_id)
            or any(len(w) > index and w[index] == actual_target_class_id for index in (18, 20))
        ]

        if not workloads:
            QMessageBox.information(
                self,
                "No Workload Entered",
                "No workload has been entered yet.\n\n"
                "Please assign at least one Faculty + Class + Subject + "
                "Periods/Week workload."
            )
            return

        gaps = get_workload_gaps(
            target_class_id=actual_target_class_id
        )

        auto_increased = False
        auto_increase_details = None

        if gaps:
            # Warning 1.
            if not self.show_low_workload_popup(gaps):
                return

            # Warning 2.
            (
                auto_increased,
                auto_increase_details
            ) = self.show_auto_increase_permission(gaps)

            # Re-check after automatic adjustment.
            if auto_increased:
                gaps = get_workload_gaps(
                    target_class_id=actual_target_class_id
                )

        else:
            if actual_target_class_id is not None:
                scope_msg = (
                    "Generate timetable for this class?\n\n"
                    "The existing timetable for this class will be replaced."
                )
            else:
                scope_msg = (
                    "Generate timetable for ALL classes?\n\n"
                    "Existing generated timetables will be replaced."
                )

            confirm = QMessageBox.question(
                self,
                "Confirm Generation",
                scope_msg,
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )

            if confirm != QMessageBox.StandardButton.Yes:
                return

        self.btn_generate.setEnabled(False)
        self.btn_generate.setText("Generating...")
        self.btn_refresh.setEnabled(False)

        self.status_label.setText(
            "Generating timetable from workload..."
        )
        self.progress_bar.setValue(20)
        QApplication.processEvents()

        try:
            self.progress_bar.setValue(55)
            QApplication.processEvents()

            # Respect the selected mode for both scopes.
            mode = (
                "random"
                if self.radio_random.isChecked()
                else "efficient"
            )

            mode_desc = (
                "Random"
                if mode == "random"
                else "Efficient"
            )

            self.status_label.setText(
                f"Generating ({mode_desc} mode)..."
            )
            QApplication.processEvents()

            # generator.py re-reads faculty_workload, so both the manually
            # entered workload and software-added workload are used together.
            result = generate_timetable(
                target_class_id=actual_target_class_id,
                mode=mode
            )

            if not result:
                raise ValueError(
                    "Could not generate timetable. Please check the workload constraints."
                )

            timetable = get_all_timetable() or []

            self.progress_bar.setValue(100)
            self.status_label.setText(
                f"Done! {len(timetable)} slots scheduled."
            )

            if auto_increased and auto_increase_details:
                added_total = int(
                    auto_increase_details.get(
                        "added",
                        0
                    )
                )

                success_message = (
                    "Timetable generated successfully.\n\n"
                    f"Mode: {mode_desc}\n"
                    f"Software increased workload: +{added_total} period(s)\n\n"
                    "The original workload + software-added workload were "
                    "used together for timetable generation.\n\n"
                    f"Scheduled slots: {len(timetable)}"
                )

            elif gaps:
                success_message = (
                    "Timetable generated successfully.\n\n"
                    f"Mode: {mode_desc}\n"
                    f"Scheduled slots: {len(timetable)}\n\n"
                    "The original lower workload was kept. Missing periods "
                    "were left as FREE PERIOD/PT according to the timetable rules."
                )

            elif actual_target_class_id is not None:
                success_message = (
                    "Timetable generated successfully.\n\n"
                    f"Mode: {mode_desc}\n"
                    f"Scheduled slots: {len(timetable)}"
                )

            else:
                success_message = (
                    "All timetables generated successfully.\n\n"
                    f"Mode: {mode_desc}\n"
                    f"Scheduled slots: {len(timetable)}"
                )

            self.load_workload_summary()

            QMessageBox.information(
                self,
                "Success",
                success_message
            )

        except ValueError as error:
            self.progress_bar.setValue(0)
            self.status_label.setText("Generation error.")

            QMessageBox.critical(
                self,
                "Generation Error",
                str(error)
            )

        except Exception as error:
            self.progress_bar.setValue(0)
            self.status_label.setText("Unexpected error.")

            QMessageBox.critical(
                self,
                "Unexpected Error",
                str(error)
            )

        finally:
            self.btn_generate.setEnabled(True)
            self.btn_generate.setText("Generate")
            self.btn_refresh.setEnabled(True)

    # =====================================================
    # VIEW TIMETABLE
    # =====================================================

    def go_to_view_timetable(self):

        if self.navigate:
            self.navigate(
                "view_timetable"
            )


# =========================================================
# STANDALONE TEST
# =========================================================

if __name__ == "__main__":

    from database.database import create_tables
    from ui.theme import apply_theme

    create_tables()

    app = (
        QApplication.instance()
        or QApplication(sys.argv)
    )

    apply_theme()

    win = GenerateTimetableWindow()

    win.show()

    sys.exit(
        app.exec()
    )
