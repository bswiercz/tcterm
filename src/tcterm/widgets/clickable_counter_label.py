from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel

class ClickableCounterLabel(QLabel):
    clicked: pyqtSignal = pyqtSignal(str)

    def __init__(self, display_text: str, search_text: str, color_name: str) -> None:
        super().__init__(display_text)
        self.search_text = search_text
        self.setStyleSheet(
            f"color: {color_name}; font-weight: bold; padding: 4px 4px 4px 0px; "
            "border-radius: 6px; background: rgba(0,0,0,0.05);"
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.search_text)
        super().mousePressEvent(event)
