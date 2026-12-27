from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QScrollArea, QFrame, QGridLayout, QVBoxLayout,
)
from sign_library import SIGNS

COLUMNS = 4


def make_card(sign):
    card = QFrame()
    card.setObjectName("card")
    card.setMinimumHeight(160)

    letter = QLabel(sign["label"])
    letter.setObjectName("cardLetter")
    tag = QLabel(sign["type"])
    tag.setObjectName("tag")
    description = QLabel(sign["description"])
    description.setWordWrap(True)

    layout = QVBoxLayout(card)
    layout.addWidget(letter)
    layout.addWidget(tag)
    layout.addWidget(description)
    layout.addStretch()
    return card


class LibraryPage(QWidget):
    def __init__(self):
        super().__init__()

        title = QLabel("Sign Library")
        title.setObjectName("pageTitle")

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search a letter, or a word like 'thumb'...")
        self.search.textChanged.connect(self.filter_cards)

        self.cards = [(sign, make_card(sign)) for sign in SIGNS]

        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.addLayout(self.grid)
        container_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addWidget(title)
        layout.addWidget(self.search)
        layout.addWidget(scroll)

        self.filter_cards("")

    def filter_cards(self, text):
        text = text.strip().lower()
        while self.grid.count():
            self.grid.takeAt(0)

        visible = []
        for sign, card in self.cards:
            if not text:
                match = True
            elif len(text) == 1:
                match = sign["label"].lower() == text
            else:
                match = text in sign["description"].lower()
            card.setVisible(match)
            if match:
                visible.append(card)

        for i, card in enumerate(visible):
            self.grid.addWidget(card, i // COLUMNS, i % COLUMNS)
