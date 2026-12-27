from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout


class HomePage(QWidget):
    def __init__(self, navigate):
        super().__init__()

        title = QLabel("Sign Language Recognition")
        title.setObjectName("heroTitle")

        subtitle = QLabel("Sign ASL letters at your webcam and turn them into text and speech.")
        subtitle.setObjectName("heroSubtitle")
        subtitle.setWordWrap(True)

        features = QLabel("24 static letters  •  J and Z with motion  •  Text-to-speech  •  Saved history")
        features.setObjectName("muted")

        start = QPushButton("Start Recognising")
        start.setObjectName("primary")
        start.clicked.connect(lambda: navigate(1))
        library = QPushButton("Open Sign Library")
        library.clicked.connect(lambda: navigate(2))
        history = QPushButton("View History")
        history.clicked.connect(lambda: navigate(3))

        buttons = QHBoxLayout()
        for button in (start, library, history):
            buttons.addWidget(button)
        buttons.addStretch()

        tips = QLabel(
            "Tips: hold a static sign steady until the green bar fills. "
            "Drop or relax your hand to type the same letter twice. "
            "For J and Z, draw the motion in one smooth movement."
        )
        tips.setObjectName("muted")
        tips.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 60, 60, 60)
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(features)
        layout.addSpacing(24)
        layout.addLayout(buttons)
        layout.addSpacing(32)
        layout.addWidget(tips)
        layout.addStretch()