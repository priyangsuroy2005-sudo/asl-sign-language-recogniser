from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QProgressBar, QVBoxLayout, QHBoxLayout,
    QGridLayout, QMessageBox, QSizePolicy,
)
from gui.video_thread import VideoThread

ACTIONS = [
    ("Space", "space"),
    ("Delete", "delete"),
    ("Clear", "clear"),
    ("Save Sentence", "save"),
    ("Speak", "speak"),
    ("Stop Speech", "stop_speech"),
]


class RecognitionPage(QWidget):
    def __init__(self, show_status):
        super().__init__()
        self.show_status = show_status
        self.thread = None
        self.last_text = ""   # restored on the next Start, so Stop doesn't lose unsaved text
        self._build_ui()
        self._set_running(False)

    def _build_ui(self):
        self.video_label = QLabel("Camera is off")
        self.video_label.setObjectName("video")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.prediction_label = QLabel("–")
        self.prediction_label.setObjectName("prediction")

        self.hold_bar = QProgressBar()
        self.hold_bar.setRange(0, 100)
        self.hold_bar.setTextVisible(False)
        self.hold_bar.setFixedHeight(8)

        self.motion_label = QLabel("Hand still")
        self.motion_label.setObjectName("muted")

        self.text_label = QLabel()
        self.text_label.setObjectName("textOutput")
        self.text_label.setWordWrap(True)
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.text_label.setMinimumHeight(140)
        self._show_text("")

        self.start_button = QPushButton("Start Camera")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self.toggle_camera)

        grid = QGridLayout()
        self.action_buttons = []
        for i, (text, command) in enumerate(ACTIONS):
            button = QPushButton(text)
            button.clicked.connect(lambda _, c=command: self.send(c))
            grid.addWidget(button, i // 2, i % 2)
            self.action_buttons.append(button)

        side = QVBoxLayout()
        side.addWidget(QLabel("Current sign"))
        side.addWidget(self.prediction_label)
        side.addWidget(self.hold_bar)
        side.addWidget(self.motion_label)
        side.addSpacing(16)
        side.addWidget(QLabel("Text"))
        side.addWidget(self.text_label)
        side.addLayout(grid)
        side.addStretch()
        side.addWidget(self.start_button)

        side_widget = QWidget()
        side_widget.setLayout(side)
        side_widget.setFixedWidth(340)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addWidget(self.video_label, stretch=1)
        layout.addWidget(side_widget)

    def toggle_camera(self):
        if self.thread is None:
            self.start_camera()
        else:
            self.stop_camera()

    def start_camera(self):
        self.thread = VideoThread(initial_text=self.last_text)
        self.thread.frame_ready.connect(self.update_frame)
        self.thread.state_ready.connect(self.update_state)
        self.thread.sentence_saved.connect(self.on_sentence_saved)
        self.thread.error.connect(self.on_error)
        self.thread.start_camera()
        self._set_running(True)
        self.video_label.setText("Starting camera...")

    def stop_camera(self):
        if self.thread is not None:
            self.thread.stop()
            self.thread = None
        self._set_running(False)
        self.video_label.clear()
        self.video_label.setText("Camera is off")
        self.prediction_label.setText("–")
        self.hold_bar.setValue(0)
        self.motion_label.setText("Hand still")

    def send(self, command):
        if self.thread is not None:
            self.thread.send(command)

    def update_frame(self, image):
        if self.thread is None:
            return
        pixmap = QPixmap.fromImage(image).scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.video_label.setPixmap(pixmap)

    def update_state(self, state):
        if self.thread is None:
            return
        if state["letter"]:
            self.prediction_label.setText(f"{state['letter']}  {state['confidence']:.0%}")
        else:
            self.prediction_label.setText("No hand")
        self.hold_bar.setValue(int(state["progress"] * 100))
        self.motion_label.setText("Moving" if state["moving"] else "Hand still")
        self.last_text = state["text"]
        self._show_text(state["text"])
        if state["accepted"]:
            self.show_status(f"Typed: {state['accepted']}", 1500)

    def on_sentence_saved(self, sentence_id):
        if sentence_id:
            self.show_status(f"Saved sentence #{sentence_id}")
        else:
            self.show_status("Nothing to save")

    def on_error(self, message):
        self.stop_camera()
        QMessageBox.warning(self, "Camera error", message)

    def _show_text(self, text):
        self.text_label.setText(text if text else "Your text will appear here")

    def _set_running(self, running):
        for button in self.action_buttons:
            button.setEnabled(running)
        self.start_button.setText("Stop Camera" if running else "Start Camera")
