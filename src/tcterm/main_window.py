from datetime import datetime

import serial
import serial.tools.list_ports

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QTextCursor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFontDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .config import load_settings, save_settings
from .highlighter import (
    apply_highlighting_to_new_lines,
    build_highlight_all_selections,
    collect_positions,
    find_next,
    reapply_all_highlighting,
)
from .serial_worker import SerialReaderThread
from .dialogs.autosave_dialog import AutosaveDialog
from .dialogs.highlight_config_dialog import HighlightConfigDialog
from .widgets.clickable_counter_label import ClickableCounterLabel

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("That Composite Terminal")
        self.setWindowIcon(QIcon("icon.ico"))
        self.resize(1500, 900)

        # Serial state
        self.serial_connection: serial.Serial | None = None
        self.reader_thread: SerialReaderThread | None = None

        # Highlight state
        self.highlight_rules: list[dict] = []
        self.highlight_match_counts: dict[str, int] = {}
        self.current_highlight_search: str | None = None
        self.highlight_positions: list[tuple[int, int]] = []
        self.current_highlight_index: int = -1

        # Search state
        self.search_text: str = ""
        self.search_color: QColor = QColor("#00AAFF")
        self.search_highlight_all: bool = False

        # Autosave state
        self.autosave_file_handle = None
        self.autosave_enabled: bool = False

        # Load persisted settings before building the UI so defaults are available
        self._settings = load_settings()
        self._apply_loaded_settings()

        self._create_ui()
        self._create_menu()
        self._refresh_ports()

        self._counter_timer = QTimer(self)
        self._counter_timer.timeout.connect(self._update_highlight_counters)
        self._counter_timer.start(1000)

        self._port_timer = QTimer(self)
        self._port_timer.timeout.connect(self._refresh_ports)
        self._port_timer.start(2000)

    # -----------------------------------------------------------------------
    # Settings helpers
    # -----------------------------------------------------------------------

    def _apply_loaded_settings(self) -> None:
        s = self._settings
        self._last_com_port: str = s["port"]
        self._last_baud_rate: str = s["baud"]
        self._last_parity: str = s["parity"]
        self._last_stop_bits: str = s["stopbits"]
        self._auto_scroll_enabled: bool = s["autoscroll"]
        self._default_font: QFont = QFont(s["font_family"], s["font_size"])
        self.highlight_rules = s["highlights"]

    # -----------------------------------------------------------------------
    # UI construction
    # -----------------------------------------------------------------------

    def _create_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(4)

        self._build_search_toolbar()
        self._build_control_toolbar()
        self._build_highlight_counter_toolbar()

        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.log_display.setFont(self._default_font)
        main_layout.addWidget(self.log_display, 1)

    def _build_search_toolbar(self) -> None:
        self._search_toolbar = QToolBar("Search")
        self._search_toolbar.setObjectName("search_toolbar")
        self._search_toolbar.setMovable(True)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self._search_toolbar)

        self._search_toolbar.addWidget(QLabel("Search:"))

        self._search_line_edit = QLineEdit()
        self._search_line_edit.setPlaceholderText("Enter text to search...")
        self._search_line_edit.setMinimumWidth(140)
        self._search_line_edit.returnPressed.connect(self._perform_search)
        self._search_toolbar.addWidget(self._search_line_edit)

        self._search_color_button = QToolButton()
        self._search_color_button.setText("Color")
        self._search_color_button.setStyleSheet(
            "background-color: #00AAFF; color: white;"
        )
        self._search_color_button.clicked.connect(self._choose_search_color)
        self._search_toolbar.addWidget(self._search_color_button)

        self._highlight_all_checkbox = QCheckBox("Highlight All")
        self._highlight_all_checkbox.stateChanged.connect(
            self._on_highlight_all_toggled
        )
        self._search_toolbar.addWidget(self._highlight_all_checkbox)

        find_next_button = QPushButton("Find Next")
        find_next_button.clicked.connect(self._perform_search)
        self._search_toolbar.addWidget(find_next_button)

    def _build_control_toolbar(self) -> None:
        self._control_toolbar = QToolBar("Controls")
        self._control_toolbar.setObjectName("control_toolbar")
        self._control_toolbar.setMovable(True)
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self._control_toolbar)

        self._control_toolbar.addWidget(QLabel("COM:"))
        self._com_port_combo = QComboBox()
        self._com_port_combo.setMinimumWidth(140)
        self._control_toolbar.addWidget(self._com_port_combo)

        self._control_toolbar.addSeparator()
        self._control_toolbar.addWidget(QLabel("Baud:"))
        self._baud_rate_combo = QComboBox()
        self._baud_rate_combo.addItems(
            ["4800", "9600", "19200", "38400", "57600",
             "115200", "230400", "460800", "921600"]
        )
        self._baud_rate_combo.setCurrentText(self._last_baud_rate)
        self._control_toolbar.addWidget(self._baud_rate_combo)

        self._control_toolbar.addSeparator()
        self._control_toolbar.addWidget(QLabel("Parity:"))
        self._parity_combo = QComboBox()
        self._parity_combo.addItems(["None", "Even", "Odd", "Mark", "Space"])
        self._parity_combo.setCurrentText(self._last_parity)
        self._control_toolbar.addWidget(self._parity_combo)

        self._control_toolbar.addSeparator()
        self._control_toolbar.addWidget(QLabel("Stop:"))
        self._stop_bits_combo = QComboBox()
        self._stop_bits_combo.addItems(["1", "1.5", "2"])
        self._stop_bits_combo.setCurrentText(self._last_stop_bits)
        self._control_toolbar.addWidget(self._stop_bits_combo)

        self._control_toolbar.addSeparator()
        self._connect_button = QPushButton("Connect")
        self._connect_button.clicked.connect(self._toggle_connection)
        self._connect_button.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white;"
            " font-weight: bold; padding: 6px 24px; }"
        )
        self._control_toolbar.addWidget(self._connect_button)

        self._control_toolbar.addSeparator()
        self._auto_scroll_checkbox = QCheckBox("Auto scroll")
        self._auto_scroll_checkbox.setChecked(self._auto_scroll_enabled)
        self._control_toolbar.addWidget(self._auto_scroll_checkbox)

        self._control_toolbar.addSeparator()
        font_button = QPushButton("Font...")
        font_button.clicked.connect(self._choose_font)
        self._control_toolbar.addWidget(font_button)

        self._control_toolbar.addSeparator()
        self._autosave_status_label = QLabel("● Autosaving: Off")
        self._autosave_status_label.setStyleSheet("color: gray;")
        self._control_toolbar.addWidget(self._autosave_status_label)

    def _build_highlight_counter_toolbar(self) -> None:
        self._highlight_counter_toolbar = QToolBar("Highlights")
        self._highlight_counter_toolbar.setObjectName("highlight_counter_toolbar")
        self._highlight_counter_toolbar.setMovable(True)

        highlights_button = QPushButton("Highlights...")
        highlights_button.clicked.connect(self._open_highlight_config)
        self._highlight_counter_toolbar.addWidget(highlights_button)

        self.addToolBar(
            Qt.ToolBarArea.LeftToolBarArea, self._highlight_counter_toolbar
        )
        self._counter_labels: list[ClickableCounterLabel] = []

    # -----------------------------------------------------------------------
    # Menu
    # -----------------------------------------------------------------------

    def _create_menu(self) -> None:
        menu_bar = self.menuBar()

        logs_menu = QMenu("Logs", self)
        logs_menu.addAction("Clear", self.log_display.clear)
        logs_menu.addAction("Save As...", self._save_log)
        logs_menu.addAction("Auto Save...", self._start_autosave)
        self._stop_autosave_action = logs_menu.addAction(
            "Stop Autosaving", self._stop_autosave
        )
        self._stop_autosave_action.setEnabled(False)

        settings_menu = QMenu("Settings", self)
        settings_menu.addAction("Font...", self._choose_font)
        settings_menu.addAction("Highlights...", self._open_highlight_config)

        menu_bar.addMenu(logs_menu)
        menu_bar.addMenu(settings_menu)

    # -----------------------------------------------------------------------
    # Qt events
    # -----------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        geometry = self._settings.get("geometry_bytes")
        state = self._settings.get("state_bytes")
        if geometry and not geometry.isEmpty():
            self.restoreGeometry(geometry)
        if state and not state.isEmpty():
            self.restoreState(state)

    def closeEvent(self, event) -> None:
        save_settings(
            geometry=self.saveGeometry(),
            state=self.saveState(),
            port=self._com_port_combo.currentText(),
            baud=self._baud_rate_combo.currentText(),
            parity=self._parity_combo.currentText(),
            stopbits=self._stop_bits_combo.currentText(),
            autoscroll=self._auto_scroll_checkbox.isChecked(),
            font=self.log_display.font(),
            highlights=self.highlight_rules,
        )
        self._disconnect_serial()
        if self.autosave_file_handle:
            self.autosave_file_handle.close()
        super().closeEvent(event)

    # -----------------------------------------------------------------------
    # Serial
    # -----------------------------------------------------------------------

    _PARITY_MAP = {
        "None": serial.PARITY_NONE,
        "Even": serial.PARITY_EVEN,
        "Odd": serial.PARITY_ODD,
        "Mark": serial.PARITY_MARK,
        "Space": serial.PARITY_SPACE,
    }
    _STOP_BITS_MAP = {
        "1": serial.STOPBITS_ONE,
        "1.5": serial.STOPBITS_ONE_POINT_FIVE,
        "2": serial.STOPBITS_TWO,
    }

    def _toggle_connection(self) -> None:
        if self.serial_connection and self.serial_connection.is_open:
            self._disconnect_serial()
        else:
            self._connect_serial()

    def _connect_serial(self) -> None:
        port = self._com_port_combo.currentText()
        if not port:
            QMessageBox.warning(self, "Error", "No port selected.")
            return
        try:
            self.serial_connection = serial.Serial(
                port=port,
                baudrate=int(self._baud_rate_combo.currentText()),
                parity=self._PARITY_MAP[self._parity_combo.currentText()],
                stopbits=self._STOP_BITS_MAP[self._stop_bits_combo.currentText()],
                bytesize=serial.EIGHTBITS,
                timeout=0.1,
            )
            self.reader_thread = SerialReaderThread(self.serial_connection)
            self.reader_thread.data_received.connect(self._on_data_received)
            self.reader_thread.start()
            self._connect_button.setText("Disconnect")
            self._connect_button.setStyleSheet(
                "QPushButton { background-color: #f44336; color: white;"
                " font-weight: bold; padding: 6px 24px; }"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Cannot open {port}:\n{exc}")

    def _disconnect_serial(self) -> None:
        if self.reader_thread:
            self.reader_thread.stop()
            self.reader_thread = None
        if self.serial_connection and self.serial_connection.is_open:
            self.serial_connection.close()
            self.serial_connection = None
        self._connect_button.setText("Connect")
        self._connect_button.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white;"
            " font-weight: bold; padding: 6px 24px; }"
        )

    def _on_data_received(self, data: bytes) -> None:
        try:
            text = data.decode("ascii", errors="replace")
            lines = text.splitlines(True)
            cursor = self.log_display.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)

            for line in lines:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                stamped = f"[{timestamp}] {line}"
                cursor.insertText(stamped)
                if self.autosave_enabled and self.autosave_file_handle:
                    self.autosave_file_handle.write(stamped)
                    self.autosave_file_handle.flush()

            apply_highlighting_to_new_lines(
                self.log_display.document(),
                len(lines),
                self.highlight_rules,
                self.highlight_match_counts,
            )
            self._update_highlight_counters()

            if self.search_text and self.search_highlight_all:
                QTimer.singleShot(0, self._perform_search)

            if self._auto_scroll_checkbox.isChecked():
                sb = self.log_display.verticalScrollBar()
                sb.setValue(sb.maximum())
        except Exception as exc:
            print(exc)

    def _refresh_ports(self) -> None:
        current_selection = self._com_port_combo.currentText()
        ports = sorted(
            serial.tools.list_ports.comports(), key=lambda p: p.device
        )
        if ports != self._last_com_port:
            self._last_com_port = ports
            self._com_port_combo.clear()
            for port in ports:
                self._com_port_combo.addItem(port.device)
            if self._com_port_combo.findText(current_selection) != -1:
                self._com_port_combo.setCurrentText(current_selection)

    def _update_highlight_counters(self) -> None:
        for label in self._counter_labels:
            label.setParent(None)
            label.deleteLater()
        self._counter_labels.clear()

        for rule in self.highlight_rules:
            display = rule["original"] or "<empty>"
            count = self.highlight_match_counts.get(rule["text"], 0)
            color_name = rule["color"].name()
            label = ClickableCounterLabel(
                f" \u25cf {display}: {count}", rule["text"], color_name
            )
            label.clicked.connect(self._on_counter_clicked)
            self._highlight_counter_toolbar.addWidget(label)
            self._counter_labels.append(label)

    def _on_counter_clicked(self, search_term: str) -> None:
        doc = self.log_display.document()

        if self.current_highlight_search == search_term:
            self.current_highlight_index += 1
            if self.current_highlight_index >= len(self.highlight_positions):
                self.current_highlight_index = 0
        else:
            self.current_highlight_search = search_term
            self.highlight_positions = collect_positions(doc, search_term)
            self.current_highlight_index = 0

        if not self.highlight_positions:
            return

        block_num, char_pos = self.highlight_positions[self.current_highlight_index]
        block = doc.findBlockByNumber(block_num)
        cursor = QTextCursor(block)
        cursor.setPosition(block.position() + char_pos)
        cursor.movePosition(
            QTextCursor.MoveOperation.Right,
            QTextCursor.MoveMode.KeepAnchor,
            len(search_term),
        )
        self.log_display.setTextCursor(cursor)
        self.log_display.ensureCursorVisible()

    def _open_highlight_config(self) -> None:
        dialog = HighlightConfigDialog(self, self.highlight_rules)
        if dialog.exec():
            old_rules = self.highlight_rules[:]
            self.highlight_rules = dialog.get_rules()
            if old_rules != self.highlight_rules:
                reapply_all_highlighting(
                    self.log_display,
                    self.highlight_rules,
                    self.highlight_match_counts,
                )
                self._update_highlight_counters()

    # -----------------------------------------------------------------------
    # Search
    # -----------------------------------------------------------------------

    def _choose_search_color(self) -> None:
        color = QColorDialog.getColor(self.search_color, self, "Search Highlight Color")
        if color.isValid():
            self.search_color = color
            self._search_color_button.setStyleSheet(
                f"background-color: {color.name()}; color: white;"
            )

    def _on_highlight_all_toggled(self) -> None:
        self.search_highlight_all = self._highlight_all_checkbox.isChecked()
        self._perform_search()

    def _perform_search(self) -> None:
        self.search_text = self._search_line_edit.text().strip()
        self.log_display.setExtraSelections([])
        if not self.search_text:
            return

        document = self.log_display.document()

        if self.search_highlight_all:
            selections = build_highlight_all_selections(
                document, self.search_text, self.search_color
            )
            self.log_display.setExtraSelections(selections)
        else:
            cursor = self.log_display.textCursor()
            start = cursor.position() + 1 if not cursor.atEnd() else 0
            selection, found_cursor = find_next(
                document, self.search_text, start, self.search_color
            )
            if selection is not None:
                self.log_display.setTextCursor(found_cursor)
                self.log_display.ensureCursorVisible()
                self.log_display.setExtraSelections([selection])

    # -----------------------------------------------------------------------
    # Log
    # -----------------------------------------------------------------------

    def _save_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save Log", "serial_log.txt")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(self.log_display.toPlainText())
                QMessageBox.information(self, "Saved", "Log saved successfully.")
            except Exception as exc:
                QMessageBox.critical(self, "Error", str(exc))

    def _start_autosave(self) -> None:
        current_path = (
            self.autosave_file_handle.name if self.autosave_file_handle else ""
        )
        dialog = AutosaveDialog(self, current_path)
        if dialog.exec():
            path = dialog.get_file_path()
            if path:
                try:
                    self.autosave_file_handle = open(path, "a", encoding="utf-8")
                    self.autosave_enabled = True
                    self._stop_autosave_action.setEnabled(True)
                    self._autosave_status_label.setText("● Autosaving: On")
                    self._autosave_status_label.setStyleSheet(
                        "color: green; font-weight: bold;"
                    )
                except Exception as exc:
                    QMessageBox.critical(self, "Error", str(exc))

    def _stop_autosave(self) -> None:
        if self.autosave_file_handle:
            self.autosave_file_handle.close()
            self.autosave_file_handle = None
        self.autosave_enabled = False
        self._stop_autosave_action.setEnabled(False)
        self._autosave_status_label.setText("● Autosaving: Off")
        self._autosave_status_label.setStyleSheet("color: gray;")

    def _choose_font(self) -> None:
        font, accepted = QFontDialog.getFont(self.log_display.font(), self)
        if accepted:
            self.log_display.setFont(font)
