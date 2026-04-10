from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

class HighlightConfigDialog(QDialog):
    def __init__(self, parent=None, highlight_rules: list[dict] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Highlight Configuration")
        self.setWindowIcon(QIcon("icon.ico"))
        self.setMinimumSize(320, 240)
        self._highlight_rules = [rule.copy() for rule in (highlight_rules or [])]
        self._setup_ui()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        buttons_layout = QHBoxLayout()
        add_button = QPushButton("Add Rule")
        remove_button = QPushButton("Remove Selected")
        add_button.clicked.connect(self._add_rule_row)
        remove_button.clicked.connect(self._remove_selected_rows)
        buttons_layout.addWidget(add_button)
        buttons_layout.addWidget(remove_button)
        buttons_layout.addStretch()

        self._rules_table = QTableWidget(0, 2)
        self._rules_table.setHorizontalHeaderLabels(
            ["Text (case-insensitive)", "Background Color"]
        )
        self._rules_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self._rules_table.setColumnWidth(1, 150)
        self._rules_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._rules_table.itemChanged.connect(self._on_item_changed)
        self._rules_table.itemClicked.connect(self._on_item_clicked)

        for rule in self._highlight_rules:
            self._add_rule_row(rule["original"], rule["color"])

        dialog_buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        dialog_buttons.accepted.connect(self.accept)
        dialog_buttons.rejected.connect(self.reject)

        main_layout.addLayout(buttons_layout)
        main_layout.addWidget(self._rules_table)
        main_layout.addWidget(dialog_buttons)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _add_rule_row(self, text: str = "", color: QColor | None = None) -> None:
        if color is None or not color.isValid():
            color = QColor("#FFFF00")

        row = self._rules_table.rowCount()
        self._rules_table.insertRow(row)
        self._rules_table.setItem(row, 0, QTableWidgetItem(text))

        color_item = QTableWidgetItem()
        color_item.setBackground(color)
        color_item.setText(color.name())
        color_item.setToolTip("Click to change color")
        color_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        self._rules_table.setItem(row, 1, color_item)

    def _remove_selected_rows(self) -> None:
        selected_rows = {
            index.row() for index in self._rules_table.selectedIndexes()
        }
        for row in sorted(selected_rows, reverse=True):
            self._rules_table.removeRow(row)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() == 0 and not item.text().strip():
            item.setText("")

    def _on_item_clicked(self, item: QTableWidgetItem) -> None:
        if item.column() == 1:
            new_color = QColorDialog.getColor(item.background().color(), self)
            if new_color.isValid():
                item.setBackground(new_color)
                item.setText(new_color.name())

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    def get_rules(self) -> list[dict]:
        rules = []
        for row in range(self._rules_table.rowCount()):
            text_item = self._rules_table.item(row, 0)
            color_item = self._rules_table.item(row, 1)
            if not text_item or not color_item:
                continue
            text = text_item.text().strip()
            if not text:
                continue

            color = color_item.background().color()
            if not color.isValid():
                color = QColor("#FFFF00")

            rules.append(
                {"original": text, "text": text.lower(), "color": color}
            )
        return rules
