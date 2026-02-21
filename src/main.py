import os
import sys

from PySide6.QtWidgets import QApplication

# Allows running both `python src/main.py` and packaged execution.
if __package__ in (None, ""):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.ui.main_window import MainWindow


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("File Downloader")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
