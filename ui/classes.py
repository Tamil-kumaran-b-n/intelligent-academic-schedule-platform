"""
Classes & Semesters Management Window & Embedded Widget in PySide6.
"""

import sys
import re
from PySide6.QtCore import Qt, QEvent, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QLineEdit, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFrame, QScrollArea, QAbstractItemView, QTabWidget, QDialog
)

from database.database import (
    add_class,
    get_all_classes,
    update_class,
    delete_class,
    search_classes
)
from ui.class_subjects import ClassSubjectsWindow


class ClassesWindow(QWidget):
    """
    Classes Management Window.

    IMPORTANT DATA MODEL:
    Each database row represents ONE class + ONE semester + ONE academic year.

    Example:
        Class Name:     BCA
        Department:     BCA
        Semester:       3
        Academic Year:  2026-2027

    The table displays that exact record once.
    It does NOT generate additional semester/year rows automatically.
    """

    def __init__(self, parent=None, container=None):
        super().__init__(container if container else parent)
        self.parent_window = parent
        self.embedded = container is not None
        self.selected_id = None
        self.records_data = []

        if not self.embedded:
            self.setWindowTitle(
                "Classes - Smart Academic Timetable Generation and Scheduling"
            )
            self.resize(1150, 720)
            self.setMinimumSize(1000, 650)

        self.setup_ui()
        self.refresh_all_classes()

        if container:
            container_layout = container.layout()
            if container_layout:
                container_layout.addWidget(self)

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        root_layout.addWidget(scroll)

        scroll_content = QWidget()
        scroll_content.setObjectName("ScrollContent")
        scroll.setWidget(scroll_content)

        main_layout = QVBoxLayout(scroll_content)
        main_layout.setContentsMargins(30, 25, 30, 30)
        main_layout.setSpacing(20)

        # =====================================================
        # HEADER
        # =====================================================
        header_card = QFrame()
        header_card.setObjectName("Card")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(25, 18, 25, 18)

        title_box = QVBoxLayout()
        title_box.setSpacing(4)

        lbl_title = QLabel("Classes")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: bold;")

        lbl_sub = QLabel("Manage classes, semesters and academic years")
        lbl_sub.setProperty("secondary", True)

        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)

        header_layout.addLayout(title_box)
        header_layout.addStretch()

        btn_assign_subjects = QPushButton("Assign Subjects")
        btn_assign_subjects.setProperty("btnStyle", "secondary")
        btn_assign_subjects.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_assign_subjects.clicked.connect(self.open_class_subjects_modal)
        header_layout.addWidget(btn_assign_subjects)

        main_layout.addWidget(header_card)

        # =====================================================
        # FORM CARD
        # =====================================================
        form_card = QFrame()
        form_card.setObjectName("Card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(25, 20, 25, 25)
        form_layout.setSpacing(15)

        form_title = QLabel("Class Info")
        form_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        form_layout.addWidget(form_title)

        grid = QGridLayout()
        grid.setSpacing(12)

        for col in range(4):
            grid.setColumnStretch(col, 1)

        # Class Name
        lbl_cname = QLabel("Class Name *")
        lbl_cname.setStyleSheet("font-weight: 600;")

        self.class_name_entry = QLineEdit()
        self.class_name_entry.setPlaceholderText("e.g. BCA")

        grid.addWidget(lbl_cname, 0, 0)
        grid.addWidget(self.class_name_entry, 1, 0)

        # Department
        lbl_dept = QLabel("Department *")
        lbl_dept.setStyleSheet("font-weight: 600;")

        self.dept_entry = QLineEdit()
        self.dept_entry.setPlaceholderText("e.g. BCA")

        grid.addWidget(lbl_dept, 0, 1)
        grid.addWidget(self.dept_entry, 1, 1)

        # Semester
        lbl_sem = QLabel("Semester *")
        lbl_sem.setStyleSheet("font-weight: 600;")

        self.sem_combo = QComboBox()

        # A class record is for one actual semester.
        # Allow all semester numbers instead of generating them automatically.
        self.sem_combo.addItems(
            [str(number) for number in range(1, 11)]
        )
        self.sem_combo.setEditable(False)
        self.sem_combo.setCurrentText("1")
        self.sem_combo.setToolTip(
            "Select the exact semester represented by this class record."
        )

        grid.addWidget(lbl_sem, 0, 2)
        grid.addWidget(self.sem_combo, 1, 2)

        # Academic Year
        lbl_ayear = QLabel("Academic Year")
        lbl_ayear.setStyleSheet("font-weight: 600;")

        self.academic_year_entry = QLineEdit()
        self.academic_year_entry.setText("2024-2025")
        self.academic_year_entry.setPlaceholderText("YYYY-YYYY")

        grid.addWidget(lbl_ayear, 0, 3)
        grid.addWidget(self.academic_year_entry, 1, 3)

        form_layout.addLayout(grid)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.btn_add = QPushButton("Add")
        self.btn_add.setProperty("btnStyle", "success")
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self.add_class_record)
        btn_layout.addWidget(self.btn_add)

        self.btn_update = QPushButton("Update")
        self.btn_update.setProperty("btnStyle", "secondary")
        self.btn_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_update.clicked.connect(self.update_class_record)
        btn_layout.addWidget(self.btn_update)

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setProperty("btnStyle", "danger")
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self.delete_class_record)
        btn_layout.addWidget(self.btn_delete)

        self.btn_clear = QPushButton("Clear")
        self.btn_clear.setProperty("btnStyle", "ghost")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self.clear_form)
        btn_layout.addWidget(self.btn_clear)

        btn_layout.addStretch()
        form_layout.addLayout(btn_layout)

        main_layout.addWidget(form_card)

        # =====================================================
        # TABLE CARD
        # =====================================================
        table_card = QFrame()
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(25, 20, 25, 25)
        table_layout.setSpacing(15)

        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)

        lbl_tbl_title = QLabel("Classes")
        lbl_tbl_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        search_layout.addWidget(lbl_tbl_title)
        search_layout.addStretch()

        self.search_entry = QLineEdit()
        self.search_entry.setPlaceholderText(
            "Search class, department, semester or academic year..."
        )
        self.search_entry.setFixedWidth(330)
        self.search_entry.textChanged.connect(self.search_records)
        search_layout.addWidget(self.search_entry)

        btn_reset = QPushButton("Reset")
        btn_reset.setProperty("btnStyle", "secondary")
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(self.reset_filters)
        search_layout.addWidget(btn_reset)

        table_layout.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Class Name",
            "Department",
            "Semester",
            "Academic Year",
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            2,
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
        self.table.setMinimumHeight(300)
        self.table.itemSelectionChanged.connect(
            self.on_table_select
        )

        table_layout.addWidget(self.table)
        main_layout.addWidget(table_card)
        main_layout.addStretch()

    # =====================================================
    # LOAD / DISPLAY
    # =====================================================

    def refresh_all_classes(self):
        self.load_classes()

    def load_classes(self, records=None):
        if records is None:
            records = get_all_classes() or []

        self.records_data = list(records)
        self.display_classes(self.records_data)

    def display_classes(self, records):
        self.table.setRowCount(0)
        self.records_data = list(records or [])

        for row_idx, rec in enumerate(self.records_data):
            self.table.insertRow(row_idx)

            # Database record format:
            # rec[0] = id
            # rec[1] = class_name
            # rec[2] = department
            # rec[3] = semester
            # rec[4] = academic_year
            visible_values = [
                rec[1] if len(rec) > 1 else "",
                rec[2] if len(rec) > 2 else "",
                rec[3] if len(rec) > 3 else "",
                rec[4] if len(rec) > 4 else "",
            ]

            for col_idx, value in enumerate(visible_values):
                item = QTableWidgetItem(
                    str(value) if value is not None else ""
                )

                if col_idx == 2:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )
                else:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignLeft
                        | Qt.AlignmentFlag.AlignVCenter
                    )

                self.table.setItem(
                    row_idx,
                    col_idx,
                    item
                )

    # =====================================================
    # SEARCH
    # =====================================================

    def search_records(self, text=None):
        query = self.search_entry.text().strip()

        if not query:
            self.load_classes()
            return

        try:
            results = search_classes(query) or []
        except Exception:
            # Fallback search against currently loaded records
            query_lower = query.lower()
            all_records = get_all_classes() or []

            results = [
                rec
                for rec in all_records
                if any(
                    query_lower in str(
                        rec[index] if len(rec) > index else ""
                    ).lower()
                    for index in range(1, 5)
                )
            ]

        self.display_classes(results)

    def reset_filters(self):
        self.search_entry.clear()
        self.load_classes()

    # =====================================================
    # TABLE SELECTION
    # =====================================================

    def on_table_select(self):
        selected_items = self.table.selectedItems()

        if not selected_items:
            return

        row = selected_items[0].row()

        if row >= len(self.records_data):
            return

        rec = self.records_data[row]

        self.selected_id = rec[0]

        self.class_name_entry.setText(
            str(rec[1] or "")
        )

        self.dept_entry.setText(
            str(rec[2] or "")
        )

        self.sem_combo.setCurrentText(
            str(rec[3] or "1")
        )

        self.academic_year_entry.setText(
            str(rec[4] or "2024-2025")
        )

    # =====================================================
    # VALIDATION
    # =====================================================

    def validate_inputs(self):
        class_name = self.class_name_entry.text().strip()
        department = self.dept_entry.text().strip()
        semester = self.sem_combo.currentText().strip()
        academic_year = self.academic_year_entry.text().strip()

        if not class_name:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Class Name is required."
            )
            self.class_name_entry.setFocus()
            return None

        if not department:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Department is required."
            )
            self.dept_entry.setFocus()
            return None

        if not semester.isdigit():
            QMessageBox.warning(
                self,
                "Validation Error",
                "Please select a valid semester."
            )
            self.sem_combo.setFocus()
            return None

        semester_number = int(semester)

        if semester_number < 1 or semester_number > 10:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Semester must be between 1 and 10."
            )
            self.sem_combo.setFocus()
            return None

        match = re.fullmatch(
            r"\s*(20\d{2})\s*-\s*(20\d{2})\s*",
            academic_year
        )

        if not match:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Academic Year must be in YYYY-YYYY format, "
                "for example 2026-2027."
            )
            self.academic_year_entry.setFocus()
            return None

        start_year = int(match.group(1))
        end_year = int(match.group(2))

        if end_year != start_year + 1:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Academic Year must represent one academic year, "
                "for example 2026-2027."
            )
            self.academic_year_entry.setFocus()
            return None

        return (
            class_name,
            department,
            semester,
            f"{start_year}-{end_year}",
        )

    # =====================================================
    # ADD
    # =====================================================

    def add_class_record(self):
        data = self.validate_inputs()

        if data is None:
            return

        class_name, department, semester, academic_year = data

        success = add_class(
            class_name=class_name,
            department=department,
            semester=semester,
            academic_year=academic_year
        )

        if success:
            QMessageBox.information(
                self,
                "Success",
                "Class created successfully."
            )

            self.clear_form()
            self.refresh_all_classes()

        else:
            QMessageBox.warning(
                self,
                "Duplicate Class",
                (
                    "This exact class record already exists "
                    "for the selected semester and academic year."
                )
            )

    # =====================================================
    # UPDATE
    # =====================================================

    def update_class_record(self):
        if self.selected_id is None:
            QMessageBox.warning(
                self,
                "Update",
                "Please select a class from the table first."
            )
            return

        data = self.validate_inputs()

        if data is None:
            return

        class_name, department, semester, academic_year = data

        success = update_class(
            record_id=self.selected_id,
            class_name=class_name,
            department=department,
            semester=semester,
            academic_year=academic_year
        )

        if success:
            QMessageBox.information(
                self,
                "Success",
                "Class updated successfully."
            )

            self.clear_form()
            self.refresh_all_classes()

        else:
            QMessageBox.warning(
                self,
                "Update Failed",
                (
                    "Another class record with the same "
                    "details may already exist."
                )
            )

    # =====================================================
    # DELETE
    # =====================================================

    def delete_class_record(self):
        if self.selected_id is None:
            QMessageBox.warning(
                self,
                "Delete",
                "Please select a class from the table first."
            )
            return

        class_name = self.class_name_entry.text().strip()
        semester = self.sem_combo.currentText().strip()
        academic_year = self.academic_year_entry.text().strip()

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            (
                f"Are you sure you want to delete:\n\n"
                f"{class_name} - Semester {semester} - {academic_year}?"
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        success = delete_class(self.selected_id)

        if success:
            QMessageBox.information(
                self,
                "Deleted",
                "Class record deleted successfully."
            )

            self.clear_form()
            self.refresh_all_classes()

        else:
            QMessageBox.critical(
                self,
                "Delete Failed",
                "Failed to delete the selected class record."
            )

    # =====================================================
    # CLEAR FORM
    # =====================================================

    def clear_form(self):
        self.selected_id = None

        self.class_name_entry.clear()
        self.dept_entry.clear()

        self.sem_combo.setCurrentText("1")
        self.academic_year_entry.setText("2024-2025")

        self.table.clearSelection()

    # =====================================================
    # CLASS SUBJECTS
    # =====================================================

    def open_class_subjects_modal(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Class Subjects")
        dialog.resize(1100, 680)

        dialog_layout = QVBoxLayout(dialog)
        dialog_layout.setContentsMargins(0, 0, 0, 0)

        ClassSubjectsWindow(
            dialog,
            preselected_class_id=self.selected_id,
            container=dialog
        )

        dialog.exec()


if __name__ == "__main__":
    from database.database import create_tables
    from ui.theme import apply_theme

    create_tables()

    app = QApplication.instance() or QApplication(sys.argv)
    apply_theme()

    win = ClassesWindow()
    win.show()

    sys.exit(app.exec())
