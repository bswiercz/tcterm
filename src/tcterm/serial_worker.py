import time

import serial
from PyQt6.QtCore import QThread, pyqtSignal

class SerialReaderThread(QThread):

    data_received: pyqtSignal = pyqtSignal(bytes)

    def __init__(self, serial_port: serial.Serial) -> None:
        super().__init__()
        self.serial_port = serial_port
        self._is_running = True

    # ------------------------------------------------------------------
    # thread
    # ------------------------------------------------------------------

    def run(self) -> None:
        while self._is_running and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    self.data_received.emit(data)
            except Exception:
                break
            time.sleep(0.001)

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    def stop(self) -> None:
        """Signal the loop to exit and block until the thread finishes."""
        self._is_running = False
        self.wait()
