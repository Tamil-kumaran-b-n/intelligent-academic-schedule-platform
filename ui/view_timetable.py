"""
View and Export Timetable Window & Embedded Widget in PySide6.
Supports interactive weekly grid, PDF generation (ReportLab / Qt PDF), and CSV export.
"""

import csv
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QLineEdit, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFrame, QScrollArea, QFileDialog, QRadioButton, QButtonGroup,
    QDialog
)

from database.database import get_all_faculty, get_all_classes
from database.workload import get_all_workloads
from database.generator import (
    get_timetable_by_class,
    get_pt_day_for_class,
    get_timetable_by_faculty,
    get_all_timetable,
    clear_timetable
)
from ui.theme import get_active_palette


class ViewTimetableWindow(QWidget):

    def __init__(
        self,
        parent=None,
        container=None,
        faculty_user=None
    ):
        super().__init__(
            container if container else parent
        )

        self.parent_window = parent
        self.embedded = container is not None
        self.faculty_user = faculty_user

        self.current_mode = (
            "class"
            if not faculty_user
            else "faculty"
        )

        self.current_id = None
        self.current_semester = None
        self.current_pt_day = None
        self.current_timetable_data = []

        self.faculty_records = []
        self.class_records = []

        if not self.embedded:

            self.setWindowTitle(
                "View Timetable - "
                "Intelligent Academic Schedule Platform"
            )

            self.resize(
                1280,
                800
            )

            self.setMinimumSize(
                1100,
                700
            )

        self.setup_ui()
        self.load_dropdowns()

        if container:

            container_layout = container.layout()

            if container_layout:

                container_layout.addWidget(
                    self
                )

    # =====================================================
    # UI
    # =====================================================

    def setup_ui(self):

        root_layout = QVBoxLayout(
            self
        )

        root_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        root_layout.setSpacing(
            0
        )

        scroll = QScrollArea(
            self
        )

        scroll.setWidgetResizable(
            True
        )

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

        # =====================================================
        # HEADER
        # =====================================================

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

        title_box.setSpacing(
            4
        )

        title_str = (
            "My Timetable"
            if self.faculty_user
            else "Timetable"
        )

        lbl_title = QLabel(
            title_str
        )

        lbl_title.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        sub_str = (
            "View schedule and download PDF"
            if self.faculty_user
            else "View schedules by class or faculty"
        )

        lbl_sub = QLabel(
            sub_str
        )

        lbl_sub.setProperty(
            "secondary",
            True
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

        # Export Buttons

        btn_pdf = QPushButton(
            "Download PDF"
        )

        btn_pdf.setProperty(
            "btnStyle",
            "primary"
        )

        btn_pdf.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        btn_pdf.clicked.connect(
            self.download_pdf
        )

        header_layout.addWidget(
            btn_pdf
        )

        btn_csv = QPushButton(
            "Export CSV"
        )

        btn_csv.setProperty(
            "btnStyle",
            "secondary"
        )

        btn_csv.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        btn_csv.clicked.connect(
            self.export_csv
        )

        header_layout.addWidget(
            btn_csv
        )

        if not self.faculty_user:

            btn_clear = QPushButton(
                "Clear All"
            )

            btn_clear.setProperty(
                "btnStyle",
                "outline-danger"
            )

            btn_clear.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            btn_clear.clicked.connect(
                self.clear_all_timetables
            )

            header_layout.addWidget(
                btn_clear
            )

        main_layout.addWidget(
            header_card
        )

        # =====================================================
        # FILTER / SELECTION CARD
        # =====================================================

        filter_card = QFrame()

        filter_card.setObjectName(
            "Card"
        )

        filter_layout = QHBoxLayout(
            filter_card
        )

        filter_layout.setContentsMargins(
            25,
            16,
            25,
            16
        )

        filter_layout.setSpacing(
            20
        )

        if not self.faculty_user:

            mode_box = QHBoxLayout()

            mode_box.setSpacing(
                15
            )

            self.radio_class = QRadioButton(
                "By Class"
            )

            self.radio_class.setChecked(
                True
            )

            self.radio_class.toggled.connect(
                self.on_mode_change
            )

            self.radio_faculty = QRadioButton(
                "By Faculty"
            )

            self.radio_faculty.toggled.connect(
                self.on_mode_change
            )

            self.mode_group = QButtonGroup(
                self
            )

            self.mode_group.addButton(
                self.radio_class
            )

            self.mode_group.addButton(
                self.radio_faculty
            )

            mode_box.addWidget(
                self.radio_class
            )

            mode_box.addWidget(
                self.radio_faculty
            )

            filter_layout.addLayout(
                mode_box
            )

            filter_layout.addSpacing(
                15
            )

        # Selector Dropdown

        self.lbl_target = QLabel(
            "Class:"
        )

        self.lbl_target.setStyleSheet(
            "font-weight: 600;"
        )

        filter_layout.addWidget(
            self.lbl_target
        )

        self.target_combo = QComboBox()

        self.target_combo.setMinimumWidth(
            320
        )

        self.target_combo.currentIndexChanged.connect(
            self.load_timetable_grid
        )

        filter_layout.addWidget(
            self.target_combo
        )

        btn_refresh = QPushButton(
            "Refresh"
        )

        btn_refresh.setProperty(
            "btnStyle",
            "secondary"
        )

        btn_refresh.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        btn_refresh.clicked.connect(
            self.load_timetable_grid
        )

        filter_layout.addWidget(
            btn_refresh
        )

        filter_layout.addStretch()

        main_layout.addWidget(
            filter_card
        )

        # =====================================================
        # TIMETABLE GRID CARD
        # =====================================================

        self.grid_card = QFrame()

        self.grid_card.setObjectName(
            "Card"
        )

        self.grid_card_layout = QVBoxLayout(
            self.grid_card
        )

        self.grid_card_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        self.grid_card_layout.setSpacing(
            15
        )

        # Title of the currently displayed timetable

        self.lbl_grid_title = QLabel(
            "Schedule"
        )

        self.lbl_grid_title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        self.grid_card_layout.addWidget(
            self.lbl_grid_title
        )

        # Table Grid for Schedule

        self.grid_table = QTableWidget()

        self.grid_table.setRowCount(
            6
        )

        self.grid_table.setColumnCount(
            6
        )

        self.grid_table.setHorizontalHeaderLabels([
            "Day Order",
            "Period 1\n09:00 - 10:00",
            "Period 2\n10:00 - 11:00",
            "Period 3\n11:15 - 12:15",
            "Period 4\n01:00 - 02:00",
            "Period 5\n02:00 - 03:00"
        ])

        self.grid_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.grid_table.horizontalHeader().setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.grid_table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.grid_table.verticalHeader().setVisible(
            False
        )

        # Compact on-screen timetable:
        # occupied cells show only Class Name + Subject Name.
        # Long names wrap instead of being shortened with "...".

        self.grid_table.setWordWrap(
            True
        )

        self.grid_table.setTextElideMode(
            Qt.TextElideMode.ElideNone
        )

        self.grid_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.grid_table.setSelectionMode(
            QTableWidget.SelectionMode.NoSelection
        )

        self.grid_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.grid_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.grid_table.setMinimumHeight(
            480
        )

        self.grid_table.setStyleSheet(
            self.grid_table.styleSheet()
            + "QTableWidget::item { padding: 5px; }"
        )

        self.grid_card_layout.addWidget(
            self.grid_table
        )

        main_layout.addWidget(
            self.grid_card
        )

        main_layout.addStretch()

    # =====================================================
    # SEMESTER HELPERS
    # =====================================================

    @staticmethod
    def normalize_semester(
        value
    ):
        """
        Normalize numeric and Roman-numeral
        semester representations.
        """

        if value is None:
            return None

        raw = str(
            value
        ).strip()

        if not raw:
            return None

        numeric = re.search(
            r"\b(\d{1,2})\b",
            raw
        )

        if numeric:

            return int(
                numeric.group(1)
            )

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

            return roman_map.get(
                roman.group(1)
            )

        return None

    @staticmethod
    def get_semester_count(
        value
    ):
        """
        Compatibility helper.

        The class dropdown no longer uses the stored
        semester as a TOTAL number of semesters.
        """

        return ViewTimetableWindow.normalize_semester(
            value
        )

    # =====================================================
    # CLASS + SEMESTER SUBJECT CODES
    # =====================================================

    def get_class_semester_subject_codes(
        self,
        class_id,
        semester
    ):
        """
        Return subject codes assigned to a particular
        class + semester.

        Current workload model:
            workload[14] = actual assigned semester.
        """

        target_semester = (
            self.normalize_semester(
                semester
            )
        )

        if target_semester is None:
            return set()

        codes = set()

        for workload in (
            get_all_workloads()
            or []
        ):

            if len(workload) <= 10:
                continue

            workload_class_id = (
                workload[4]
            )

            if workload_class_id != class_id:
                continue

            assigned_semester = (
                workload[14]
                if len(workload) > 14
                else ""
            )

            assigned_semester = (
                self.normalize_semester(
                    assigned_semester
                )
            )

            # Older workload fallback.

            if (
                assigned_semester is None
                and len(workload) > 7
            ):

                assigned_semester = (
                    self.normalize_semester(
                        workload[7]
                    )
                )

            if (
                assigned_semester
                != target_semester
            ):
                continue

            subject_code = str(
                workload[10]
                or ""
            ).strip()

            if subject_code:

                codes.add(
                    subject_code.upper()
                )

        return codes

    # =====================================================
    # CLASS TIMETABLE SEMESTER FILTER
    # =====================================================

    def filter_class_timetable_by_semester(
        self,
        class_id,
        semester,
        data
    ):
        """
        Keep only timetable slots belonging to
        the selected class semester.

        Current generator:
            timetable.semester = row[8].

        Older generator:
            subject semester = row[7].

        Final fallback:
            semester-specific workload subject mapping.
        """

        target_semester = (
            self.normalize_semester(
                semester
            )
        )

        if target_semester is None:

            return list(
                data or []
            )

        rows = list(
            data or []
        )

        if not rows:
            return []

        # ---------------------------------------------------------
        # 1. Current semester-aware timetable output.
        # ---------------------------------------------------------

        has_timetable_semester = any(
            len(row) > 8
            and row[8] not in (
                None,
                ""
            )
            for row in rows
        )

        if has_timetable_semester:

            filtered = []

            for row in rows:

                row_semester = (
                    self.normalize_semester(
                        row[8]
                    )
                    if len(row) > 8
                    else None
                )

                if (
                    row_semester
                    == target_semester
                ):

                    filtered.append(
                        row
                    )

            return filtered

        # ---------------------------------------------------------
        # 2. Older generator output.
        # ---------------------------------------------------------

        has_subject_semester = any(
            len(row) > 7
            and row[7] not in (
                None,
                ""
            )
            for row in rows
        )

        if has_subject_semester:

            filtered = []

            for row in rows:

                row_semester = (
                    self.normalize_semester(
                        row[7]
                    )
                    if len(row) > 7
                    else None
                )

                if (
                    row_semester
                    == target_semester
                ):

                    filtered.append(
                        row
                    )

            if filtered:

                return filtered

        # ---------------------------------------------------------
        # 3. Workload subject mapping.
        # ---------------------------------------------------------

        subject_codes = (
            self.get_class_semester_subject_codes(
                class_id,
                target_semester
            )
        )

        if not subject_codes:

            return rows

        return [
            row
            for row in rows
            if (
                str(
                    row[3]
                    if len(row) > 3
                    else ""
                ).strip().upper()
                in subject_codes
            )
        ]

    # =====================================================
    # LOAD DROPDOWNS
    # =====================================================

    def load_dropdowns(
        self
    ):

        self.class_records = (
            get_all_classes()
            or []
        )

        self.faculty_records = (
            get_all_faculty()
            or []
        )

        self.update_target_combo()

    # =====================================================
    # MODE CHANGE
    # =====================================================

    def on_mode_change(
        self
    ):

        self.current_mode = (
            "class"
            if self.radio_class.isChecked()
            else "faculty"
        )

        self.current_semester = None

        self.update_target_combo()

    # =====================================================
    # CLASS SORTING
    # =====================================================

    @staticmethod
    def get_class_sort_key(
        class_name
    ):
        """
        Sort classes by academic year first,
        then course/class name.

        Supported examples:

            I BCA
            II BCA
            III BCA

            1st BCA
            2nd BCA
            3rd BCA

            1 BCA
            2 BCA
            3 BCA

            BCA 1
            BCA 2
            BCA 3

            BCA I
            BCA II
            BCA III
        """

        raw = str(
            class_name or ""
        ).strip()

        normalized = " ".join(
            raw.split()
        )

        upper = normalized.upper()

        roman_values = {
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

        # -------------------------------------------------
        # I BCA / II BCA / III BCA
        # -------------------------------------------------

        match = re.match(
            r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\b\s*(.*)$",
            upper
        )

        if match:

            return (
                roman_values.get(
                    match.group(1),
                    999
                ),
                match.group(2).strip(),
                upper
            )

        # -------------------------------------------------
        # 1st BCA / 2nd BCA / 3rd BCA
        # -------------------------------------------------

        match = re.match(
            r"^(\d+)(?:ST|ND|RD|TH)\b\s*(.*)$",
            upper
        )

        if match:

            return (
                int(
                    match.group(1)
                ),
                match.group(2).strip(),
                upper
            )

        # -------------------------------------------------
        # 1 BCA / 2 BCA / 3 BCA
        # -------------------------------------------------

        match = re.match(
            r"^(\d+)\b\s*(.*)$",
            upper
        )

        if match:

            return (
                int(
                    match.group(1)
                ),
                match.group(2).strip(),
                upper
            )

        # -------------------------------------------------
        # BCA 1 / BCA 2 / BCA 3
        # -------------------------------------------------

        match = re.match(
            r"^(.*?)\s+(\d+)\s*$",
            upper
        )

        if match:

            return (
                int(
                    match.group(2)
                ),
                match.group(1).strip(),
                upper
            )

        # -------------------------------------------------
        # BCA I / BCA II / BCA III
        # -------------------------------------------------

        match = re.match(
            r"^(.*?)\s+(I|II|III|IV|V|VI|VII|VIII|IX|X)\s*$",
            upper
        )

        if match:

            return (
                roman_values.get(
                    match.group(2),
                    999
                ),
                match.group(1).strip(),
                upper
            )

        return (
            999,
            upper,
            upper
        )

    # =====================================================
    # UPDATE TARGET COMBO
    # =====================================================

    def update_target_combo(
        self
    ):
        """
        Build the timetable selection dropdown.

        IMPORTANT:

        One database class record
        =
        One dropdown option.

        The semester stored on that class record
        is the ONLY semester shown for that record.

        Example:

            III BCA
            Semester = 5

        Result:

            III BCA - Semester 5

        It will NOT generate:

            III BCA - Semester 1
            III BCA - Semester 2
            III BCA - Semester 3
            III BCA - Semester 4
            III BCA - Semester 5
        """

        self.target_combo.blockSignals(
            True
        )

        self.target_combo.clear()

        # =================================================
        # FACULTY USER
        # =================================================

        if self.faculty_user:

            self.current_mode = "faculty"

            self.lbl_target.setText(
                "Faculty:"
            )

            fac_user_id = (
                self.faculty_user.get(
                    "id"
                )
            )

            fac_id = (
                self.faculty_user.get(
                    "faculty_id"
                )
            )

            fac_code = (
                self.faculty_user.get(
                    "faculty_code"
                )
            )

            fac_full_name = (
                self.faculty_user.get(
                    "full_name"
                )
                or ""
            )

            fac_username = (
                self.faculty_user.get(
                    "username",
                    ""
                )
            )

            matched_fac = None

            for f in self.faculty_records:

                if (
                    fac_id is not None
                    and f[0] == fac_id
                ):

                    matched_fac = f
                    break

                if (
                    fac_code
                    and str(
                        f[1]
                    ).strip().lower()
                    ==
                    str(
                        fac_code
                    ).strip().lower()
                ):

                    matched_fac = f
                    break

                if (
                    fac_full_name
                    and str(
                        f[2]
                    ).strip().lower()
                    ==
                    str(
                        fac_full_name
                    ).strip().lower()
                ):

                    matched_fac = f
                    break

                if (
                    fac_username
                    and (
                        str(
                            f[1]
                        ).strip().lower()
                        ==
                        str(
                            fac_username
                        ).strip().lower()
                        or
                        str(
                            f[2]
                        ).strip().lower()
                        ==
                        str(
                            fac_username
                        ).strip().lower()
                    )
                ):

                    matched_fac = f
                    break

            if matched_fac:

                self.target_combo.addItem(
                    f"{matched_fac[2]} "
                    f"({matched_fac[3]})",
                    matched_fac[0]
                )

            else:

                display_name = (
                    fac_full_name
                    or fac_username
                    or "Faculty"
                )

                self.target_combo.addItem(
                    display_name,
                    (
                        fac_id
                        if fac_id is not None
                        else fac_user_id
                    )
                )

        # =================================================
        # BY CLASS
        # =================================================

        elif self.current_mode == "class":

            self.lbl_target.setText(
                "Select Class:"
            )

            # Sort:
            # Year 1
            # Year 2
            # Year 3
            #
            # Inside each year:
            # course/class name ascending.

            sorted_classes = sorted(
                self.class_records,
                key=lambda record:
                    self.get_class_sort_key(
                        record[1]
                        if len(record) > 1
                        else ""
                    )
            )

            for c in sorted_classes:

                cid = c[0]

                cname = str(
                    c[1]
                    if len(c) > 1
                    else ""
                ).strip()

                # IMPORTANT:
                # c[3] is the actual semester stored
                # for this class record.
                #
                # It is NOT the total number
                # of semesters.

                actual_semester = (
                    self.normalize_semester(
                        c[3]
                        if len(c) > 3
                        else ""
                    )
                )

                if (
                    actual_semester is None
                    or actual_semester < 1
                ):

                    continue

                # One class record = one option.

                self.target_combo.addItem(
                    f"{cname} - Semester "
                    f"{actual_semester}",
                    {
                        "class_id": cid,
                        "semester": actual_semester
                    }
                )

        # =================================================
        # BY FACULTY
        # =================================================

        else:

            self.lbl_target.setText(
                "Select Faculty:"
            )

            for f in self.faculty_records:

                fid = f[0]

                fcode = (
                    f[1]
                    if len(f) > 1
                    else ""
                )

                fname = (
                    f[2]
                    if len(f) > 2
                    else ""
                )

                dept = (
                    f[3]
                    if len(f) > 3
                    else ""
                )

                self.target_combo.addItem(
                    f"{fname} ({dept}) • {fcode}",
                    fid
                )

        self.target_combo.blockSignals(
            False
        )

        self.load_timetable_grid()

    # =====================================================
    # LOAD TIMETABLE GRID
    # =====================================================

    def load_timetable_grid(
        self
    ):

        if self.target_combo.count() == 0:

            self.current_id = None
            self.current_semester = None
            self.current_pt_day = None

            self.render_empty_grid(
                "No records available to display."
            )

            return

        selected_data = (
            self.target_combo.currentData()
        )

        # -------------------------------------------------
        # CLASS MODE
        # -------------------------------------------------

        if self.current_mode == "class":

            if isinstance(
                selected_data,
                dict
            ):

                target_id = (
                    selected_data.get(
                        "class_id"
                    )
                )

                target_semester = (
                    selected_data.get(
                        "semester"
                    )
                )

            else:

                target_id = selected_data
                target_semester = None

            self.current_id = target_id
            self.current_semester = target_semester
            self.current_pt_day = (
                get_pt_day_for_class(target_id, target_semester)
                if target_id and target_semester is not None
                else None
            )

            if not target_id:

                self.render_empty_grid(
                    "Please select a valid class and semester."
                )

                return

            title = (
                self.target_combo.currentText()
            )

            self.lbl_grid_title.setText(
                f"Timetable Schedule: {title}"
            )

            raw_data = (
                get_timetable_by_class(
                    target_id
                )
                or []
            )

            data = (
                self.filter_class_timetable_by_semester(
                    target_id,
                    target_semester,
                    raw_data
                )
            )

        # -------------------------------------------------
        # FACULTY MODE
        # -------------------------------------------------

        else:

            target_id = selected_data

            self.current_id = target_id
            self.current_semester = None
            self.current_pt_day = None

            if not target_id:

                self.render_empty_grid(
                    "Please select a valid class "
                    "or faculty member."
                )

                return

            self.lbl_grid_title.setText(
                f"Faculty Schedule: "
                f"{self.target_combo.currentText()}"
            )

            data = (
                get_timetable_by_faculty(
                    target_id
                )
                or []
            )

        self.current_timetable_data = data

        if not data:

            self.render_empty_grid(
                "No generated timetable slots found "
                "for this selection.\n"
                "Generate a timetable from the "
                "'Generate Timetable' menu first."
            )

            return

        self.render_grid(
            data
        )

    # =====================================================
    # FACULTY SLOT SEMESTER
    # =====================================================

    def get_faculty_slot_semester(
        self,
        slot
    ):
        """
        Return the real semester for a faculty timetable cell.

        Priority:
        1. timetable.semester from current generator
        2. workload.semester
        3. subject/class semester legacy fallbacks
        """

        if not slot:
            return ""

        # -------------------------------------------------
        # Current semester-aware generator.
        # -------------------------------------------------

        if (
            len(slot) > 8
            and slot[8] not in (
                None,
                ""
            )
        ):

            value = (
                self.normalize_semester(
                    slot[8]
                )
            )

            if value is not None:

                return str(
                    value
                )

        # -------------------------------------------------
        # Match timetable slot to workload.
        # -------------------------------------------------

        class_name = str(
            slot[3]
            if len(slot) > 3
            else ""
        ).strip().casefold()

        subject_code = str(
            slot[4]
            if len(slot) > 4
            else ""
        ).strip().casefold()

        subject_name = str(
            slot[5]
            if len(slot) > 5
            else ""
        ).strip().casefold()

        candidates = []

        for workload in (
            get_all_workloads()
            or []
        ):

            if len(workload) <= 14:
                continue

            workload_class = str(
                workload[5]
                or ""
            ).strip().casefold()

            workload_code = str(
                workload[10]
                or ""
            ).strip().casefold()

            workload_name = str(
                workload[11]
                or ""
            ).strip().casefold()

            if workload_class != class_name:
                continue

            code_match = (
                bool(subject_code)
                and workload_code == subject_code
            )

            name_match = (
                bool(subject_name)
                and workload_name == subject_name
            )

            if not (
                code_match
                or name_match
            ):

                continue

            semester = (
                self.normalize_semester(
                    workload[14]
                )
            )

            if semester is not None:

                candidates.append(
                    semester
                )

        unique_candidates = list(
            dict.fromkeys(
                candidates
            )
        )

        if len(
            unique_candidates
        ) == 1:

            return str(
                unique_candidates[0]
            )

        # -------------------------------------------------
        # Legacy fallbacks.
        # -------------------------------------------------

        if (
            len(slot) > 7
            and slot[7] not in (
                None,
                ""
            )
        ):

            value = (
                self.normalize_semester(
                    slot[7]
                )
            )

            if value is not None:

                return str(
                    value
                )

        if (
            len(slot) > 6
            and slot[6] not in (
                None,
                ""
            )
        ):

            value = (
                self.normalize_semester(
                    slot[6]
                )
            )

            if value is not None:

                return str(
                    value
                )

        if unique_candidates:

            return str(
                unique_candidates[0]
            )

        return ""

    # =====================================================
    # SCREEN CELL TEXT
    # =====================================================

    def get_screen_cell_text(
        self,
        slot
    ):
        """
        Screen timetable:

        Class View:
            Class Name
            Subject Name

        Faculty View:
            Class Name (Sem X)
            Subject Name
        """

        if not slot:
            return ""

        if self.current_mode == "class":

            class_name = str(
                slot[2]
                if len(slot) > 2
                else ""
            ).strip()

            subject_name = str(
                slot[4]
                if len(slot) > 4
                else ""
            ).strip()

        else:

            class_name = str(
                slot[3]
                if len(slot) > 3
                else ""
            ).strip()

            subject_name = str(
                slot[5]
                if len(slot) > 5
                else ""
            ).strip()

            semester = ""

            if (
                len(slot) > 8
                and slot[8] not in (
                    None,
                    ""
                )
            ):

                semester = str(
                    slot[8]
                ).strip()

            elif (
                len(slot) > 7
                and slot[7] not in (
                    None,
                    ""
                )
            ):

                semester = str(
                    slot[7]
                ).strip()

            elif (
                len(slot) > 6
                and slot[6] not in (
                    None,
                    ""
                )
            ):

                semester = str(
                    slot[6]
                ).strip()

            if (
                class_name
                and semester
            ):

                class_name = (
                    f"{class_name} "
                    f"(Sem {semester})"
                )

        lines = []

        if class_name:
            lines.append(
                class_name
            )

        if subject_name:
            lines.append(
                subject_name
            )

        # Room numbers belong to the generated faculty/software timetable.
        # The class timetable intentionally remains room-free.
        if self.current_mode != "class" and len(slot) > 9 and slot[9]:
            lines.append(f"Room: {slot[9]}")

        return (
            "\n".join(lines)
            if lines
            else "—"
        )

    # =====================================================
    # SCREEN CELL FONT
    # =====================================================

    def get_screen_cell_font(
        self
    ):
        """
        Keep timetable cell text readable
        at 90/100/120% UI scaling.
        """

        base_font = (
            self.grid_table.font()
        )

        point_size = (
            base_font.pointSizeF()
        )

        if point_size <= 0:

            point_size = 10.0

        size = max(
            8.0,
            min(
                11.0,
                point_size * 0.90
            )
        )

        font = QFont(
            base_font
        )

        font.setPointSizeF(
            size
        )

        font.setBold(
            False
        )

        return font

    # =====================================================
    # FIT ROWS
    # =====================================================

    def fit_timetable_rows(
        self
    ):

        self.grid_table.resizeRowsToContents()

        required_heights = [
            self.grid_table.rowHeight(
                row
            )
            for row in range(
                self.grid_table.rowCount()
            )
        ]

        total_required = sum(
            required_heights
        )

        viewport_height = (
            self.grid_table.viewport().height()
        )

        if viewport_height <= 0:
            return

        if (
            total_required
            < viewport_height
        ):

            extra = (
                viewport_height
                - total_required
            ) // max(
                1,
                self.grid_table.rowCount()
            )

            for row in range(
                self.grid_table.rowCount()
            ):

                self.grid_table.setRowHeight(
                    row,
                    required_heights[row]
                    + extra
                )

    # =====================================================
    # EMPTY GRID
    # =====================================================

    def render_empty_grid(
        self,
        msg
    ):

        palette = (
            get_active_palette()
        )

        self.grid_table.clearContents()

        self.grid_table.setRowCount(
            6
        )

        for day in range(
            1,
            7
        ):

            row_idx = day - 1

            day_item = QTableWidgetItem(
                f"Day Order {day}"
            )

            day_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            day_item.setForeground(
                QColor(
                    palette.TEXT_PRIMARY
                )
            )

            self.grid_table.setItem(
                row_idx,
                0,
                day_item
            )

            for p in range(
                1,
                6
            ):

                empty_item = QTableWidgetItem(
                    "—"
                )

                empty_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                empty_item.setForeground(
                    QColor(
                        palette.TEXT_MUTED
                    )
                )

                self.grid_table.setItem(
                    row_idx,
                    p,
                    empty_item
                )

    def get_empty_slot_label(self, period, day_order=None):
        """Return the correct label for an unoccupied timetable cell.

        Semester 1 has no PT period. For Semester 2+, ONLY the generator's
        persisted PT day at Period 5 is labelled ``PT PERIOD``. Other empty
        Period-5 cells are ordinary unscheduled cells and remain ``—``.
        This prevents a class from displaying multiple PT periods when it
        simply has other unused Period-5 cells.
        """
        if (
            self.current_mode == "class"
            and self.current_pt_day is not None
            and period == 5
            and day_order == self.current_pt_day
        ):
            return "PT PERIOD"

        return "—"

    # =====================================================
    # RENDER GRID
    # =====================================================

    def render_grid(
        self,
        data
    ):

        palette = (
            get_active_palette()
        )

        self.grid_table.clearContents()

        self.grid_table.setRowCount(
            6
        )

        cell_font = (
            self.get_screen_cell_font()
        )

        slot_map = {}

        for row in data:

            day_o = row[0]
            period = row[1]

            slot_map[
                (day_o, period)
            ] = row

        for day in range(
            1,
            7
        ):

            row_idx = day - 1

            day_item = QTableWidgetItem(
                f"Day Order {day}"
            )

            day_item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
                |
                Qt.AlignmentFlag.AlignVCenter
            )

            day_font = QFont(
                cell_font
            )

            day_font.setBold(
                True
            )

            day_item.setFont(
                day_font
            )

            day_item.setForeground(
                QColor(
                    palette.TEXT_PRIMARY
                )
            )

            day_item.setToolTip(
                f"Day Order {day}"
            )

            self.grid_table.setItem(
                row_idx,
                0,
                day_item
            )

            for p in range(
                1,
                6
            ):

                col_idx = p

                slot = slot_map.get(
                    (day, p)
                )

                if slot:

                    cell_text = (
                        self.get_screen_cell_text(
                            slot
                        )
                    )

                    item = QTableWidgetItem(
                        cell_text
                    )

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                        |
                        Qt.AlignmentFlag.AlignVCenter
                    )

                    item.setFont(
                        cell_font
                    )

                    item.setBackground(
                        QColor(
                            palette.BG_TIMETABLE_SLOT
                        )
                    )

                    item.setForeground(
                        QColor(
                            palette.TEXT_PRIMARY
                        )
                    )

                    item.setToolTip(
                        cell_text.replace(
                            "\n",
                            " • "
                        )
                    )

                    self.grid_table.setItem(
                        row_idx,
                        col_idx,
                        item
                    )

                else:

                    item = QTableWidgetItem(
                        self.get_empty_slot_label(p, day)
                    )

                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                        |
                        Qt.AlignmentFlag.AlignVCenter
                    )

                    item.setFont(
                        cell_font
                    )

                    item.setBackground(
                        QColor(
                            palette.BG_TIMETABLE_FREE
                        )
                    )

                    item.setForeground(
                        QColor(
                            palette.TEXT_MUTED
                        )
                    )

                    item.setToolTip(
                        "PT PERIOD" if self.get_empty_slot_label(p, day) == "PT PERIOD" else "No scheduled class"
                    )

                    self.grid_table.setItem(
                        row_idx,
                        col_idx,
                        item
                    )

        self.fit_timetable_rows()

    # =====================================================
    # DOWNLOAD PATH
    # =====================================================

    def get_download_path(
        self,
        ext="pdf"
    ):

        name_clean = re.sub(
            r'[\\/*?:"<>|]',
            "",
            self.target_combo.currentText()
        ).strip().replace(
            " ",
            "_"
        )

        default_dir = str(
            Path.home()
            / "Downloads"
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        return os.path.join(
            default_dir,
            f"Timetable_{name_clean}_{timestamp}.{ext}"
        )

    # =====================================================
    # PDF
    # =====================================================

    def download_pdf(
        self
    ):

        if not self.current_timetable_data:

            QMessageBox.warning(
                self,
                "Export PDF",
                "No timetable schedule available to export."
            )

            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Timetable PDF",
            self.get_download_path(
                "pdf"
            ),
            "PDF Files (*.pdf)"
        )

        if not save_path:
            return

        try:

            from reportlab.lib.pagesizes import (
                letter,
                landscape,
                A4
            )

            from reportlab.lib import colors

            from reportlab.lib.styles import (
                getSampleStyleSheet,
                ParagraphStyle
            )

            from reportlab.platypus import (
                SimpleDocTemplate,
                Paragraph,
                Spacer,
                Table,
                TableStyle
            )

            doc = SimpleDocTemplate(
                save_path,
                pagesize=landscape(A4),
                rightMargin=20,
                leftMargin=20,
                topMargin=20,
                bottomMargin=20
            )

            elements = []

            styles = (
                getSampleStyleSheet()
            )

            title_style = ParagraphStyle(
                "DocTitle",
                parent=styles["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=18,
                alignment=1,
                textColor=colors.HexColor(
                    "#1E293B"
                ),
                spaceAfter=6
            )

            sub_style = ParagraphStyle(
                "DocSub",
                parent=styles["Normal"],
                fontName="Helvetica",
                fontSize=11,
                alignment=1,
                textColor=colors.HexColor(
                    "#64748B"
                ),
                spaceAfter=14
            )

            title_txt = (
                f"Academic Timetable — "
                f"{self.target_combo.currentText()}"
            )

            elements.append(
                Paragraph(
                    title_txt,
                    title_style
                )
            )

            elements.append(
                Paragraph(
                    f"Generated on "
                    f"{datetime.now().strftime('%d %B %Y, %I:%M %p')}"
                    f" • Smart Timetable System",
                    sub_style
                )
            )

            headers = [
                "Day Order",
                "Period 1 (09:00-10:00)",
                "Period 2 (10:00-11:00)",
                "Period 3 (11:15-12:15)",
                "Period 4 (01:00-02:00)",
                "Period 5 (02:00-03:00)"
            ]

            table_data = [
                headers
            ]

            slot_map = {
                (
                    r[0],
                    r[1]
                ): r
                for r in self.current_timetable_data
            }

            for day in range(
                1,
                7
            ):

                row = [
                    f"Day Order {day}"
                ]

                for p in range(
                    1,
                    6
                ):

                    s = slot_map.get(
                        (day, p)
                    )

                    if s:

                        if self.current_mode == "class":

                            row.append(
                                f"{s[3]}\n"
                                f"{s[4]}\n"
                                f"({s[5]})"
                            )

                        else:

                            faculty_semester = (
                                self.get_faculty_slot_semester(
                                    s
                                )
                            )

                            sem_str = (
                                f" (Sem {faculty_semester})"
                                if faculty_semester
                                else ""
                            )

                            row.append(
                                f"{s[4]}\n"
                                f"{s[5]}\n"
                                f"({s[3]}{sem_str})"
                                + (f"\nRoom: {s[9]}" if len(s) > 9 and s[9] else "")
                            )

                    else:

                        row.append(
                            self.get_empty_slot_label(p, day)
                        )

                table_data.append(
                    row
                )

            pdf_table = Table(
                table_data,
                colWidths=[
                    90,
                    140,
                    140,
                    140,
                    140,
                    140
                ]
            )

            pdf_table.setStyle(
                TableStyle([
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(
                            "#2563EB"
                        )
                    ),

                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white
                    ),

                    (
                        "ALIGN",
                        (0, 0),
                        (-1, -1),
                        "CENTER"
                    ),

                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE"
                    ),

                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold"
                    ),

                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, 0),
                        9
                    ),

                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, 0),
                        8
                    ),

                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, 0),
                        8
                    ),

                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.HexColor(
                            "#CBD5E1"
                        )
                    ),

                    (
                        "BACKGROUND",
                        (0, 1),
                        (0, -1),
                        colors.HexColor(
                            "#F1F5F9"
                        )
                    ),

                    (
                        "FONTNAME",
                        (0, 1),
                        (0, -1),
                        "Helvetica-Bold"
                    ),

                    (
                        "FONTSIZE",
                        (0, 1),
                        (-1, -1),
                        8
                    )
                ])
            )

            elements.append(
                pdf_table
            )

            doc.build(
                elements
            )

            QMessageBox.information(
                self,
                "PDF Exported",
                f"Timetable PDF exported successfully!\n\n"
                f"Saved to:\n{save_path}"
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to generate PDF:\n{e}"
            )

    # =====================================================
    # CSV
    # =====================================================

    def export_csv(
        self
    ):

        if not self.current_timetable_data:

            QMessageBox.warning(
                self,
                "Export CSV",
                "No timetable schedule available to export."
            )

            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Timetable CSV",
            self.get_download_path(
                "csv"
            ),
            "CSV Files (*.csv)"
        )

        if not save_path:
            return

        try:

            with open(
                save_path,
                mode="w",
                newline="",
                encoding="utf-8"
            ) as f:

                writer = csv.writer(
                    f
                )

                writer.writerow([
                    "Timetable Schedule",
                    self.target_combo.currentText()
                ])

                writer.writerow([
                    "Exported At",
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                ])

                writer.writerow([])

                writer.writerow([
                    "Day Order",
                    "Period 1",
                    "Period 2",
                    "Period 3",
                    "Period 4",
                    "Period 5"
                ])

                slot_map = {
                    (
                        r[0],
                        r[1]
                    ): r
                    for r in self.current_timetable_data
                }

                for day in range(
                    1,
                    7
                ):

                    row = [
                        f"Day Order {day}"
                    ]

                    for p in range(
                        1,
                        6
                    ):

                        s = slot_map.get(
                            (day, p)
                        )

                        if s:

                            if (
                                self.current_mode
                                == "class"
                            ):

                                row.append(
                                    f"{s[3]} - "
                                    f"{s[4]} "
                                    f"({s[5]})"
                                )

                            else:

                                faculty_semester = (
                                    self.get_faculty_slot_semester(
                                        s
                                    )
                                )

                                sem_str = (
                                    f" (Sem {faculty_semester})"
                                    if faculty_semester
                                    else ""
                                )

                                row.append(
                                    f"{s[4]} - "
                                    f"{s[5]} "
                                    f"({s[3]}"
                                    f"{sem_str})"
                                    + (f" - Room: {s[9]}" if len(s) > 9 and s[9] else "")
                                )

                        else:

                            row.append(
                                self.get_empty_slot_label(p, day)
                            )

                    writer.writerow(
                        row
                    )

            QMessageBox.information(
                self,
                "CSV Exported",
                f"Timetable CSV exported successfully!\n\n"
                f"Saved to:\n{save_path}"
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export CSV:\n{e}"
            )

    # =====================================================
    # CLEAR ALL
    # =====================================================

    def clear_all_timetables(
        self
    ):

        confirm = QMessageBox.question(
            self,
            "Confirm Clear Timetable",
            "Are you sure you want to completely "
            "remove the generated timetable?\n\n"
            "This will clear all scheduled slots "
            "across all classes.",
            QMessageBox.StandardButton.Yes
            |
            QMessageBox.StandardButton.No
        )

        if (
            confirm
            == QMessageBox.StandardButton.Yes
        ):

            success = (
                clear_timetable()
            )

            if success:

                QMessageBox.information(
                    self,
                    "Cleared",
                    "Timetable data successfully removed."
                )

                self.load_timetable_grid()

            else:

                QMessageBox.critical(
                    self,
                    "Error",
                    "Failed to clear timetable."
                )


# =========================================================
# DIRECT RUN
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

    win = ViewTimetableWindow()

    win.show()

    sys.exit(
        app.exec()
    )
