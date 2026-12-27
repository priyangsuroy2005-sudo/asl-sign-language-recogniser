from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
    QVBoxLayout, QHBoxLayout, QHeaderView, QMessageBox, QAbstractItemView,
)
import database
from tts import speak


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    return table


class HistoryPage(QWidget):
    def __init__(self):
        super().__init__()
        database.init_db()

        self.sentences_table = make_table(["Sentence", "Saved at"])
        speak_button = QPushButton("Speak Selected")
        speak_button.clicked.connect(self.speak_selected)
        delete_button = QPushButton("Delete Selected")
        delete_button.clicked.connect(self.delete_selected)

        sentence_buttons = QHBoxLayout()
        sentence_buttons.addWidget(speak_button)
        sentence_buttons.addWidget(delete_button)
        sentence_buttons.addStretch()

        sentences_tab = QWidget()
        sentences_layout = QVBoxLayout(sentences_tab)
        sentences_layout.addWidget(self.sentences_table)
        sentences_layout.addLayout(sentence_buttons)

        self.log_table = make_table(["Sign", "Confidence", "Time"])
        clear_button = QPushButton("Clear History")
        clear_button.clicked.connect(self.clear_log)

        log_buttons = QHBoxLayout()
        log_buttons.addWidget(clear_button)
        log_buttons.addStretch()

        log_tab = QWidget()
        log_layout = QVBoxLayout(log_tab)
        log_layout.addWidget(self.log_table)
        log_layout.addLayout(log_buttons)

        tabs = QTabWidget()
        tabs.addTab(sentences_tab, "Saved Sentences")
        tabs.addTab(log_tab, "Recognition Log")

        title = QLabel("History")
        title.setObjectName("pageTitle")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addWidget(title)
        layout.addWidget(tabs)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self):
        sentences = database.get_sentences()
        self.sentences_table.setRowCount(len(sentences))
        for r, row in enumerate(sentences):
            item = QTableWidgetItem(row["text"])
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.sentences_table.setItem(r, 0, item)
            self.sentences_table.setItem(r, 1, QTableWidgetItem(row["created_at"].replace("T", " ")))

        history = database.get_history(200)
        self.log_table.setRowCount(len(history))
        for r, row in enumerate(history):
            self.log_table.setItem(r, 0, QTableWidgetItem(row["label"]))
            self.log_table.setItem(r, 1, QTableWidgetItem(f"{row['confidence']:.0%}"))
            self.log_table.setItem(r, 2, QTableWidgetItem(row["created_at"].replace("T", " ")))

    def _selected_sentence(self):
        row = self.sentences_table.currentRow()
        if row < 0:
            return None, None
        item = self.sentences_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole), item.text()

    def speak_selected(self):
        _, text = self._selected_sentence()
        if text:
            speak(text)

    def delete_selected(self):
        sentence_id, text = self._selected_sentence()
        if sentence_id is None:
            return
        answer = QMessageBox.question(self, "Delete sentence", f'Delete "{text}"?')
        if answer == QMessageBox.StandardButton.Yes:
            database.delete_sentence(sentence_id)
            self.refresh()

    def clear_log(self):
        answer = QMessageBox.question(self, "Clear history", "Delete the entire recognition log?")
        if answer == QMessageBox.StandardButton.Yes:
            database.clear_history()
            self.refresh()