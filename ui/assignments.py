"""
Faculty Workload Management Window & Embedded Widget in PySide6.
"""

import sys
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QLineEdit, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFrame, QScrollArea, QAbstractItemView
)

from database.database import (
    get_all_faculty,
    get_all_classes,
    get_all_subjects
)

from database.workload import (
    add_workload,
    get_all_workloads,
    update_workload,
    delete_workload
)


class AssignmentsWindow(QWidget):

    def __init__(
        self,
        parent=None,
        preselected_faculty_id=None,
        container=None
    ):
        super().__init__(
            container if container else parent
        )

        self.parent_window = parent
        self.embedded = container is not None
        self.preselected_faculty_id = (
            preselected_faculty_id
        )
        self.selected_workload_id = None
        self.class_selectors = []
        self.class_selector_rows = []

        self.faculty_records = []
        self.class_records = []
        self.subject_records = []

        if not self.embedded:

            self.setWindowTitle(
                "Faculty Workload Management - "
                "Smart Academic Timetable Management System"
            )

            self.resize(
                1150,
                720
            )

            self.setMinimumSize(
                1000,
                650
            )

        self.setup_ui()

        self.load_dropdowns()

        self.load_workloads()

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

        lbl_title = QLabel(
            "Workload"
        )

        lbl_title.setStyleSheet(
            "font-size: 22px; font-weight: bold;"
        )

        lbl_sub = QLabel(
            "Assign subjects and teaching periods to faculty"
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

        main_layout.addWidget(
            header_card
        )

        # =====================================================
        # FORM CARD
        # =====================================================

        form_card = QFrame()

        form_card.setObjectName(
            "Card"
        )

        form_layout = QVBoxLayout(
            form_card
        )

        form_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        form_layout.setSpacing(
            15
        )

        form_title = QLabel(
            "Assign Workload"
        )

        form_title.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )

        form_layout.addWidget(
            form_title
        )

        grid = QGridLayout()

        grid.setSpacing(
            14
        )

        for column in range(
            5
        ):
            grid.setColumnStretch(
                column,
                1
            )

        # =====================================================
        # FACULTY
        # =====================================================

        lbl_fac = QLabel(
            "Faculty *"
        )

        lbl_fac.setStyleSheet(
            "font-weight: 600;"
        )

        self.faculty_combo = QComboBox()

        grid.addWidget(
            lbl_fac,
            0,
            0
        )

        grid.addWidget(
            self.faculty_combo,
            1,
            0
        )

        # =====================================================
        # CLASS
        # =====================================================

        lbl_cls = QLabel(
            "Class 1 *"
        )

        lbl_cls.setStyleSheet(
            "font-weight: 600;"
        )

        self.class_combo = QComboBox()

        self.class_combo.currentIndexChanged.connect(
            self.on_class_combo_changed
        )

        grid.addWidget(
            lbl_cls,
            0,
            1
        )

        grid.addWidget(
            self.class_combo,
            1,
            1
        )

        # =====================================================
        # OPTIONAL COMBINED CLASSES (maximum four classes total)
        # =====================================================

        self.combine_container = QWidget()
        self.combine_layout = QVBoxLayout(self.combine_container)
        self.combine_layout.setContentsMargins(0, 0, 0, 0)
        self.combine_layout.setSpacing(5)
        self.btn_add_combined_class = QPushButton("+ Combine Class")
        self.btn_add_combined_class.clicked.connect(self.add_combined_class_selector)
        self.combine_layout.addWidget(self.btn_add_combined_class)
        self.class2_combo = None

        grid.addWidget(
            QLabel("Combined Classes"),
            0,
            2
        )

        grid.addWidget(
            self.combine_container,
            1,
            2
        )

        # =====================================================
        # SUBJECT
        # =====================================================

        lbl_sub = QLabel(
            "Subject *"
        )

        lbl_sub.setStyleSheet(
            "font-weight: 600;"
        )

        self.subject_combo = QComboBox()

        grid.addWidget(
            lbl_sub,
            0,
            3
        )

        grid.addWidget(
            self.subject_combo,
            1,
            3
        )

        # =====================================================
        # PERIODS
        # =====================================================

        lbl_periods = QLabel(
            "Periods/Week *"
        )

        lbl_periods.setStyleSheet(
            "font-weight: 600;"
        )

        self.periods_entry = QLineEdit(
            "4"
        )

        self.periods_entry.setPlaceholderText(
            "4"
        )

        grid.addWidget(
            lbl_periods,
            0,
            4
        )

        grid.addWidget(
            self.periods_entry,
            1,
            4
        )

        form_layout.addLayout(
            grid
        )

        # =====================================================
        # BUTTONS
        # =====================================================

        btn_layout = QHBoxLayout()

        btn_layout.setSpacing(
            10
        )

        self.btn_add = QPushButton(
            "Assign"
        )

        self.btn_add.setProperty(
            "btnStyle",
            "success"
        )

        self.btn_add.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_add.clicked.connect(
            self.add_workload_record
        )

        btn_layout.addWidget(
            self.btn_add
        )

        self.btn_update = QPushButton(
            "Update"
        )

        self.btn_update.setProperty(
            "btnStyle",
            "secondary"
        )

        self.btn_update.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_update.clicked.connect(
            self.update_workload_record
        )

        btn_layout.addWidget(
            self.btn_update
        )

        self.btn_delete = QPushButton(
            "Delete"
        )

        self.btn_delete.setProperty(
            "btnStyle",
            "danger"
        )

        self.btn_delete.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_delete.clicked.connect(
            self.delete_workload_record
        )

        btn_layout.addWidget(
            self.btn_delete
        )

        self.btn_clear = QPushButton(
            "Clear"
        )

        self.btn_clear.setProperty(
            "btnStyle",
            "ghost"
        )

        self.btn_clear.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.btn_clear.clicked.connect(
            self.clear_form
        )

        btn_layout.addWidget(
            self.btn_clear
        )

        btn_layout.addStretch()

        form_layout.addLayout(
            btn_layout
        )

        main_layout.addWidget(
            form_card
        )

        # =====================================================
        # TABLE CARD
        # =====================================================

        table_card = QFrame()

        table_card.setObjectName(
            "Card"
        )

        table_layout = QVBoxLayout(
            table_card
        )

        table_layout.setContentsMargins(
            25,
            20,
            25,
            25
        )

        table_layout.setSpacing(
            15
        )

        filter_layout = QHBoxLayout()

        filter_layout.setSpacing(
            10
        )

        lbl_tbl = QLabel(
            "Workload List"
        )

        lbl_tbl.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )

        filter_layout.addWidget(
            lbl_tbl
        )

        filter_layout.addStretch()

        filter_layout.addWidget(
            QLabel(
                "Faculty:"
            )
        )

        self.filter_faculty_combo = QComboBox()

        self.filter_faculty_combo.setMinimumWidth(
            220
        )

        self.filter_faculty_combo.currentIndexChanged.connect(
            self.filter_table_by_faculty
        )

        filter_layout.addWidget(
            self.filter_faculty_combo
        )

        btn_show_all = QPushButton(
            "Show All"
        )

        btn_show_all.setProperty(
            "btnStyle",
            "secondary"
        )

        btn_show_all.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        btn_show_all.clicked.connect(
            lambda:
                self.filter_faculty_combo.setCurrentIndex(
                    0
                )
        )

        filter_layout.addWidget(
            btn_show_all
        )

        table_layout.addLayout(
            filter_layout
        )

        # =====================================================
        # WORKLOAD TABLE
        # =====================================================

        self.table = QTableWidget()

        self.table.setColumnCount(
            8
        )

        self.table.setHorizontalHeaderLabels([
            "Faculty Name",
            "Class Name",
            "Class 2",
            "Semester",
            "Subject Code",
            "Subject Name",
            "Hrs / Wk",
            "Adjustment"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.horizontalHeader().setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setSectionResizeMode(
            6,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setSectionResizeMode(
            7,
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setMinimumHeight(
            300
        )

        self.table.itemSelectionChanged.connect(
            self.on_table_select
        )

        table_layout.addWidget(
            self.table
        )

        main_layout.addWidget(
            table_card
        )

        main_layout.addStretch()

    # =====================================================
    # HELPERS
    # =====================================================

    @staticmethod
    def normalize_semester(
        value
    ):
        """
        Convert common semester representations into an integer.

        Supports:
            1
            "1"
            "I Semester"
            "Semester 1"
            "IV"
            "IV Semester"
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
                "X": 10
            }

            return roman_map.get(
                roman.group(1)
            )

        return None

    @staticmethod
    def get_class_base_name(
        class_name
    ):
        """
        Remove an old generated ordinal prefix
        from a class name.
        """

        return re.sub(
            r"^\s*\d+(?:st|nd|rd|th)\s+",
            "",
            str(
                class_name or ""
            ).strip(),
            flags=re.IGNORECASE
        ).strip()

    @staticmethod
    def get_semester_count(
        value
    ):
        """
        Compatibility helper.

        The class dropdown does NOT use this to generate
        Semester 1..N options anymore.

        The actual semester stored on the class record
        is used directly.
        """

        return AssignmentsWindow.normalize_semester(
            value
        )

    def get_selected_class_info(
        self
    ):
        """
        Return:

            (class_id, semester)

        The combo stores:

            {
                "class_id": ...,
                "semester": ...
            }
        """

        data = (
            self.class_combo.currentData()
        )

        if isinstance(
            data,
            dict
        ):

            return (
                data.get(
                    "class_id"
                ),
                data.get(
                    "semester"
                )
            )

        if data is None:
            return None, None

        try:

            return (
                int(data),
                None
            )

        except (
            TypeError,
            ValueError
        ):

            return (
                data,
                None
            )

    def find_subject_id_by_record(
        self,
        subject_id
    ):

        for index, subject in enumerate(
            self.subject_records
        ):

            if subject[0] == subject_id:
                return subject[0]

        return None

    # =====================================================
    # CLASS SORTING
    # =====================================================

    @staticmethod
    def get_class_sort_key(
        class_name
    ):
        """
        Sort classes by academic year first,
        then course name.

        Supported formats:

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
            "X": 10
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

        # Unknown format
        return (
            999,
            upper,
            upper
        )

    # =====================================================
    # LOAD DROPDOWNS
    # =====================================================

    def load_dropdowns(
        self
    ):

        # =================================================
        # FACULTY
        # =================================================

        self.faculty_records = (
            get_all_faculty()
            or []
        )

        self.faculty_combo.clear()

        self.filter_faculty_combo.clear()

        self.filter_faculty_combo.addItem(
            "All Faculty Members",
            None
        )

        selected_idx = 0

        for idx, faculty in enumerate(
            self.faculty_records
        ):

            fid = faculty[0]

            fname = (
                faculty[2]
                if len(faculty) > 2
                else ""
            )

            dept = (
                faculty[3]
                if len(faculty) > 3
                else ""
            )

            display = (
                f"{fname} ({dept})"
            )

            self.faculty_combo.addItem(
                display,
                fid
            )

            self.filter_faculty_combo.addItem(
                display,
                fid
            )

            if (
                self.preselected_faculty_id
                is not None
                and fid
                == self.preselected_faculty_id
            ):

                selected_idx = idx

        if self.faculty_records:

            self.faculty_combo.setCurrentIndex(
                selected_idx
            )

        # =================================================
        # CLASSES
        # =================================================
        #
        # ONE class database record = ONE option.
        #
        # Example:
        #
        # Class Name:
        #     III BCA
        #
        # Semester:
        #     5
        #
        # Dropdown:
        #
        #     III BCA - Semester 5
        #
        # It will NOT generate:
        #
        #     III BCA - Semester 1
        #     III BCA - Semester 2
        #     III BCA - Semester 3
        #     III BCA - Semester 4
        #     III BCA - Semester 5
        #
        # Only the actual class record's semester
        # is shown.
        #
        # Sorting:
        #
        #     Year 1 classes
        #     Year 2 classes
        #     Year 3 classes
        #
        # Within each year:
        #
        #     Course/class name ascending
        # =================================================

        self.class_records = (
            get_all_classes()
            or []
        )

        sorted_classes = sorted(
            self.class_records,
            key=lambda record:
                self.get_class_sort_key(
                    record[1]
                    if len(record) > 1
                    else ""
                )
        )

        self.class_combo.blockSignals(
            True
        )

        self.class_combo.clear()

        for class_record in sorted_classes:

            cid = class_record[0]

            cname = self.get_class_base_name(
                class_record[1]
                if len(class_record) > 1
                else ""
            )

            actual_semester = (
                self.normalize_semester(
                    class_record[3]
                    if len(class_record) > 3
                    else ""
                )
            )

            if (
                actual_semester is None
                or actual_semester < 1
            ):

                continue

            self.class_combo.addItem(
                f"{cname} - Semester {actual_semester}",
                {
                    "class_id": cid,
                    "semester": actual_semester
                }
            )

        self.class_combo.blockSignals(
            False
        )

        self.combined_class_options = []
        for class_record in sorted_classes:
            cid = class_record[0]
            cname = self.get_class_base_name(class_record[1] if len(class_record) > 1 else "")
            actual_semester = self.normalize_semester(class_record[3] if len(class_record) > 3 else "")
            if actual_semester is None or actual_semester < 1:
                continue
            self.combined_class_options.append((
                f"{cname} - Semester {actual_semester}",
                {"class_id": cid, "semester": actual_semester}
            ))

        for combo in self.class_selectors:
            self.populate_combined_class_combo(combo)

        # =================================================
        # SUBJECTS
        # =================================================

        self.subject_records = (
            get_all_subjects()
            or []
        )

        self.on_class_combo_changed()

        self.refresh_subject_dropdown()

    def populate_combined_class_combo(self, combo):
        combo.blockSignals(True)
        previous_id = None
        previous_data = combo.currentData()
        if isinstance(previous_data, dict):
            previous_id = previous_data.get("class_id")
        combo.clear()
        combo.addItem("Select class", None)
        for label, data in getattr(self, "combined_class_options", []):
            combo.addItem(label, data)
            if data["class_id"] == previous_id:
                combo.setCurrentIndex(combo.count() - 1)
        combo.blockSignals(False)

    def add_combined_class_selector(self, selected_class_id=None):
        if len(self.class_selectors) >= 3:
            return None

        row = QWidget(self.combine_container)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(QLabel(f"Class {len(self.class_selectors) + 2}", row))
        combo = QComboBox(row)
        combo.setMinimumWidth(135)
        self.populate_combined_class_combo(combo)
        row_layout.addWidget(combo, 1)
        # Use a plain ASCII hyphen here: some Windows fonts do not render
        # the Unicode minus glyph used by the previous version.
        remove_button = QPushButton("-", row)
        remove_button.setFixedSize(34, 34)
        remove_button.setStyleSheet(
            "QPushButton { font-size: 20px; font-weight: 700; padding: 0px; min-height: 0px; }"
        )
        remove_button.setToolTip("Remove this combined class")
        row_layout.addWidget(remove_button)
        self.combine_layout.insertWidget(self.combine_layout.count() - 1, row)
        self.class_selector_rows.append(row)
        self.class_selectors.append(combo)
        if self.class2_combo is None:
            self.class2_combo = combo
        remove_button.clicked.connect(lambda checked=False, target=combo: self.remove_combined_class_selector(target))
        combo.currentIndexChanged.connect(self.update_combine_button)
        if selected_class_id is not None:
            for index in range(combo.count()):
                data = combo.itemData(index)
                if isinstance(data, dict) and data.get("class_id") == selected_class_id:
                    combo.setCurrentIndex(index)
                    break
        self.update_combine_button()
        return combo

    def remove_combined_class_selector(self, combo):
        if combo not in self.class_selectors:
            return
        index = self.class_selectors.index(combo)
        self.class_selectors.pop(index)
        row = self.class_selector_rows.pop(index)
        self.combine_layout.removeWidget(row)
        row.deleteLater()
        self.class2_combo = self.class_selectors[0] if self.class_selectors else None
        for position, selector_row in enumerate(self.class_selector_rows, start=2):
            label = selector_row.layout().itemAt(0).widget()
            if label is not None:
                label.setText(f"Class {position}")
        self.update_combine_button()

    def update_combine_button(self):
        remaining = 3 - len(self.class_selectors)
        self.btn_add_combined_class.setVisible(remaining > 0)
        self.btn_add_combined_class.setText("+ Combine Class" if remaining > 0 else "Maximum 4 classes")

    def get_combined_class_ids(self, primary_class_id):
        ids = []
        for combo in self.class_selectors:
            data = combo.currentData()
            class_id = data.get("class_id") if isinstance(data, dict) else None
            if class_id is not None:
                ids.append(class_id)
        all_ids = [primary_class_id] + ids
        if len(all_ids) != len(set(all_ids)):
            return None
        return ids

    # =====================================================
    # SUBJECT DROPDOWN
    # =====================================================

    def refresh_subject_dropdown(
        self,
        preferred_subject_id=None
    ):
        """
        Populate the Subject dropdown using the
        selected class semester.
        """

        (
            _,
            selected_semester
        ) = self.get_selected_class_info()

        self.subject_combo.blockSignals(
            True
        )

        self.subject_combo.clear()

        matched = []

        for subject in self.subject_records:

            sid = subject[0]

            code = (
                subject[1]
                if len(subject) > 1
                else ""
            )

            name = (
                subject[2]
                if len(subject) > 2
                else ""
            )

            subject_semester = (
                subject[4]
                if len(subject) > 4
                else ""
            )

            normalized_subject_semester = (
                self.normalize_semester(
                    subject_semester
                )
            )

            if (
                selected_semester is not None
                and normalized_subject_semester
                is not None
                and normalized_subject_semester
                != selected_semester
            ):

                continue

            display = (
                f"{code} - {name}"
            )

            self.subject_combo.addItem(
                display,
                sid
            )

            matched.append(
                sid
            )

        self.subject_combo.blockSignals(
            False
        )

        if (
            preferred_subject_id
            is not None
            and preferred_subject_id
            in matched
        ):

            index = (
                self.subject_combo.findData(
                    preferred_subject_id
                )
            )

            if index >= 0:

                self.subject_combo.setCurrentIndex(
                    index
                )

        elif self.subject_combo.count() > 0:

            self.subject_combo.setCurrentIndex(
                0
            )

    # =====================================================
    # CLASS SELECTION
    # =====================================================

    def on_class_combo_changed(
        self
    ):

        self.refresh_subject_dropdown()

    # =====================================================
    # LOAD WORKLOADS
    # =====================================================

    def load_workloads(
        self,
        records=None
    ):

        if records is None:

            records = (
                get_all_workloads()
                or []
            )

        self.records_data = records

        self.table.setRowCount(
            0
        )

        for row_idx, rec in enumerate(
            records
        ):

            self.table.insertRow(
                row_idx
            )

            # -------------------------------------------------
            # WORKLOAD RECORD
            #
            # rec[14] = assigned semester
            # rec[15] = software-added periods
            # rec[16] = combined Class 2 id
            # rec[17] = combined Class 2 name
            # -------------------------------------------------

            fname = (
                rec[3]
                if len(rec) > 3
                else ""
            )

            cname = self.get_class_base_name(
                rec[5]
                if len(rec) > 5
                else ""
            )

            combined_names = [
                self.get_class_base_name(rec[index])
                for index in (17, 19, 21)
                if len(rec) > index and rec[index]
            ]
            combined_names = "\n".join(combined_names) if combined_names else "-Null"

            assigned_semester = (
                rec[14]
                if len(rec) > 14
                else (
                    rec[7]
                    if len(rec) > 7
                    else ""
                )
            )

            normalized_semester = (
                self.normalize_semester(
                    assigned_semester
                )
            )

            sem = (
                f"Semester {normalized_semester}"
                if normalized_semester is not None
                else str(
                    assigned_semester
                    or "—"
                )
            )

            scode = (
                rec[10]
                if len(rec) > 10
                else ""
            )

            sname = (
                rec[11]
                if len(rec) > 11
                else ""
            )

            hrs = (
                rec[13]
                if len(rec) > 13
                else ""
            )

            software_added = 0

            if len(rec) > 15:

                try:

                    software_added = int(
                        rec[15]
                        or 0
                    )

                except (
                    TypeError,
                    ValueError
                ):

                    software_added = 0

            adjustment = (
                f"Software +{software_added}"
                if software_added > 0
                else "Manual"
            )

            row_items = [
                str(fname),
                str(cname),
                str(combined_names),
                str(sem),
                str(scode),
                str(sname),
                str(hrs),
                adjustment
            ]

            for col_idx, value in enumerate(
                row_items
            ):

                item = QTableWidgetItem(
                    value
                )

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                    if col_idx in [
                        3,
                        4,
                        6,
                        7
                    ]
                    else (
                        Qt.AlignmentFlag.AlignLeft
                        |
                        Qt.AlignmentFlag.AlignVCenter
                    )
                )

                if (
                    col_idx == 7
                    and value.startswith(
                        "Software +"
                    )
                ):

                    item.setToolTip(
                        "This workload was increased automatically "
                        "by the software. "
                        + value
                    )

                self.table.setItem(
                    row_idx,
                    col_idx,
                    item
                )

    # =====================================================
    # FACULTY FILTER
    # =====================================================

    def filter_table_by_faculty(
        self
    ):

        selected_fid = (
            self.filter_faculty_combo.currentData()
        )

        all_workloads = (
            get_all_workloads()
            or []
        )

        if selected_fid is None:

            self.load_workloads(
                all_workloads
            )

        else:

            filtered = [
                workload
                for workload in all_workloads
                if (
                    len(workload) > 1
                    and workload[1]
                    == selected_fid
                )
            ]

            self.load_workloads(
                filtered
            )

    # =====================================================
    # TABLE SELECTION
    # =====================================================

    def on_table_select(
        self
    ):

        selected_items = (
            self.table.selectedItems()
        )

        if not selected_items:
            return

        row = (
            selected_items[0].row()
        )

        if (
            row
            >= len(
                self.records_data
            )
        ):

            return

        rec = (
            self.records_data[
                row
            ]
        )

        self.selected_workload_id = (
            rec[0]
        )

        fid = (
            rec[1]
            if len(rec) > 1
            else None
        )

        cid = (
            rec[4]
            if len(rec) > 4
            else None
        )

        combined_class_ids = [rec[index] for index in (16, 18, 20) if len(rec) > index and rec[index] is not None]

        sid = (
            rec[9]
            if len(rec) > 9
            else None
        )

        hrs = (
            rec[13]
            if len(rec) > 13
            else 4
        )

        assigned_semester = (
            rec[14]
            if len(rec) > 14
            else None
        )

        normalized_assigned_semester = (
            self.normalize_semester(
                assigned_semester
            )
        )

        # -------------------------------------------------
        # FACULTY
        # -------------------------------------------------

        for index in range(
            self.faculty_combo.count()
        ):

            if (
                self.faculty_combo.itemData(
                    index
                )
                == fid
            ):

                self.faculty_combo.setCurrentIndex(
                    index
                )

                break

        # -------------------------------------------------
        # CLASS + SEMESTER
        # -------------------------------------------------

        selected_class_index = -1

        for index in range(
            self.class_combo.count()
        ):

            data = (
                self.class_combo.itemData(
                    index
                )
            )

            if not isinstance(
                data,
                dict
            ):

                continue

            if (
                data.get(
                    "class_id"
                )
                != cid
            ):

                continue

            if (
                normalized_assigned_semester
                is None
                or
                data.get(
                    "semester"
                )
                ==
                normalized_assigned_semester
            ):

                selected_class_index = (
                    index
                )

                break

        if selected_class_index >= 0:

            self.class_combo.setCurrentIndex(
                selected_class_index
            )

        # -------------------------------------------------
        # CLASS 2 / COMBINED CLASS
        # -------------------------------------------------

        while self.class_selectors:
            self.remove_combined_class_selector(self.class_selectors[-1])
        for combined_class_id in combined_class_ids:
            self.add_combined_class_selector(combined_class_id)

        # -------------------------------------------------
        # SUBJECT
        # -------------------------------------------------

        self.refresh_subject_dropdown(
            preferred_subject_id=sid
        )

        # -------------------------------------------------
        # PERIODS
        # -------------------------------------------------

        self.periods_entry.setText(
            str(hrs)
        )

    # =====================================================
    # CLEAR
    # =====================================================

    def clear_form(
        self
    ):

        self.selected_workload_id = (
            None
        )

        self.periods_entry.setText(
            "4"
        )

        while self.class_selectors:
            self.remove_combined_class_selector(self.class_selectors[-1])

        self.table.clearSelection()

    # =====================================================
    # ADD
    # =====================================================

    def add_workload_record(
        self
    ):

        faculty_id = (
            self.faculty_combo.currentData()
        )

        if not faculty_id:

            QMessageBox.warning(
                self,
                "Validation Error",
                "Please select a faculty member."
            )

            return

        (
            class_id,
            semester
        ) = self.get_selected_class_info()

        if not class_id:

            QMessageBox.warning(
                self,
                "Validation Error",
                "Please select a class."
            )

            return

        if semester is None:

            QMessageBox.warning(
                self,
                "Validation Error",
                "Please select a class semester."
            )

            return

        combined_class_ids = self.get_combined_class_ids(class_id)

        if combined_class_ids is None:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Each combined class must be different. Please choose each class only once."
            )
            return

        subject_id = (
            self.subject_combo.currentData()
        )

        if not subject_id:

            QMessageBox.warning(
                self,
                "Validation Error",
                "No subject is available for the selected semester."
            )

            return

        try:

            hours = int(
                self.periods_entry.text().strip()
            )

            if (
                hours < 1
                or hours > 30
            ):

                raise ValueError()

        except ValueError:

            QMessageBox.warning(
                self,
                "Validation Error",
                "Periods/Week must be an integer between 1 and 30."
            )

            return

        workload_id = add_workload(
            faculty_id=faculty_id,
            class_id=class_id,
            subject_id=subject_id,
            priority="Normal",
            periods_per_week=hours,
            semester=semester,
            class2_id=combined_class_ids[0] if len(combined_class_ids) > 0 else None,
            class3_id=combined_class_ids[1] if len(combined_class_ids) > 1 else None,
            class4_id=combined_class_ids[2] if len(combined_class_ids) > 2 else None
        )

        if workload_id is not None:

            QMessageBox.information(
                self,
                "Success",
                "Faculty workload assigned successfully!"
            )

            self.clear_form()

            self.load_workloads()

        else:

            QMessageBox.critical(
                self,
                "Error",
                "Failed to assign workload. "
                "This Faculty-Class-Subject-Semester "
                "combination already exists."
            )

    # =====================================================
    # UPDATE
    # =====================================================

    def update_workload_record(
        self
    ):

        if not self.selected_workload_id:

            QMessageBox.warning(
                self,
                "Update",
                "Please select a workload record "
                "from the table to update."
            )

            return

        faculty_id = (
            self.faculty_combo.currentData()
        )

        (
            class_id,
            semester
        ) = self.get_selected_class_info()

        subject_id = (
            self.subject_combo.currentData()
        )

        combined_class_ids = self.get_combined_class_ids(class_id)

        if combined_class_ids is None:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Each combined class must be different. Please choose each class only once."
            )
            return

        if (
            not faculty_id
            or not class_id
            or semester is None
            or not subject_id
        ):

            QMessageBox.warning(
                self,
                "Validation Error",
                "Please select Faculty, "
                "Class Semester, and Subject."
            )

            return

        try:

            hours = int(
                self.periods_entry.text().strip()
            )

            if (
                hours < 1
                or hours > 30
            ):

                raise ValueError()

        except ValueError:

            QMessageBox.warning(
                self,
                "Validation Error",
                "Periods/Week must be an integer "
                "between 1 and 30."
            )

            return

        success = update_workload(
            workload_id=self.selected_workload_id,
            faculty_id=faculty_id,
            class_id=class_id,
            subject_id=subject_id,
            priority="Normal",
            periods_per_week=hours,
            semester=semester,
            class2_id=combined_class_ids[0] if len(combined_class_ids) > 0 else None,
            class3_id=combined_class_ids[1] if len(combined_class_ids) > 1 else None,
            class4_id=combined_class_ids[2] if len(combined_class_ids) > 2 else None
        )

        if success:

            QMessageBox.information(
                self,
                "Success",
                "Workload updated successfully!"
            )

            self.clear_form()

            self.load_workloads()

        else:

            QMessageBox.critical(
                self,
                "Error",
                "Failed to update workload."
            )

    # =====================================================
    # DELETE
    # =====================================================

    def delete_workload_record(
        self
    ):

        if not self.selected_workload_id:

            QMessageBox.warning(
                self,
                "Delete",
                "Please select a workload record "
                "from the table to delete."
            )

            return

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to remove "
            "this faculty workload assignment?",
            QMessageBox.StandardButton.Yes
            |
            QMessageBox.StandardButton.No
        )

        if (
            confirm
            ==
            QMessageBox.StandardButton.Yes
        ):

            success = delete_workload(
                self.selected_workload_id
            )

            if success:

                QMessageBox.information(
                    self,
                    "Deleted",
                    "Workload deleted successfully."
                )

                self.clear_form()

                self.load_workloads()

            else:

                QMessageBox.critical(
                    self,
                    "Error",
                    "Failed to delete workload."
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

    win = AssignmentsWindow()

    win.show()

    sys.exit(
        app.exec()
    )
