from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QPushButton, QLabel, QStackedWidget,
    QVBoxLayout, QHBoxLayout, QButtonGroup,
)
from gui.home_page import HomePage
from gui.recognition_page import RecognitionPage
from gui.library_page import LibraryPage
from gui.history_page import HistoryPage

PAGES = ["Home", "Recognise", "Sign Library", "History"]
RECOGNITION_INDEX = 1


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sign Language Recognition")
        self.resize(1200, 760)

        self.recognition_page = RecognitionPage(self.show_status)
        self.stack = QStackedWidget()
        for page in [HomePage(self.go_to), self.recognition_page, LibraryPage(), HistoryPage()]:
            self.stack.addWidget(page)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)
        side_layout = QVBoxLayout(sidebar)

        app_title = QLabel("ASL Recogniser")
        app_title.setObjectName("appTitle")
        side_layout.addWidget(app_title)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for i, name in enumerate(PAGES):
            button = QPushButton(name)
            button.setCheckable(True)
            button.clicked.connect(lambda _, idx=i: self.go_to(idx))
            self.nav_group.addButton(button, i)
            side_layout.addWidget(button)
        side_layout.addStretch()

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.stack, stretch=1)
        self.setCentralWidget(central)

        self.go_to(0)

    def go_to(self, index):
        if self.stack.currentIndex() == RECOGNITION_INDEX and index != RECOGNITION_INDEX:
            self.recognition_page.stop_camera()
        self.stack.setCurrentIndex(index)
        self.nav_group.button(index).setChecked(True)

    def show_status(self, message, timeout=3000):
        self.statusBar().showMessage(message, timeout)

    def closeEvent(self, event):
        self.recognition_page.stop_camera()
        event.accept()