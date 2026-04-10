from datetime import datetime

from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

class AutosaveDialog(QDialog):
    def __init__(self, parent=None, current_file_path: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Auto Save Log")
        self._setup_ui(current_file_path)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _setup_ui(self, current_file_path: str) -> None:
        layout = QVBoxLayout(self)

        file_layout = QHBoxLayout()
        self._file_path_edit = QLineEdit(current_file_path)
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self._browse_file)
        file_layout.addWidget(self._file_path_edit)
        file_layout.addWidget(browse_button)

        start_button = QPushButton("Start Autosaving")
        start_button.clicked.connect(self.accept)

        layout.addWidget(QLabel("Save to file:"))
        layout.addLayout(file_layout)
        layout.addWidget(start_button)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _browse_file(self) -> None:
        dt_now = datetime.now().strftime("%d_%m_%y-%H_%M_%S")
        default = self._file_path_edit.text() or f"serial_log_{dt_now}.txt"
        file_path, _ = QFileDialog.getSaveFileName(self, "Choose Log File", default)
        if file_path:
            self._file_path_edit.setText(file_path)

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    def get_file_path(self) -> str:
        return self._file_path_edit.text().strip()
