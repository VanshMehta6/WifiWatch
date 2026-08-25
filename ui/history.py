from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QTableWidget, QTableWidgetItem, QHeaderView,
                               QComboBox, QLabel, QPushButton)
from PySide6.QtCore import Qt
from database.database import Database
from core.statistics import Statistics

class HistoryWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Connection History")
        self.setGeometry(200, 200, 600, 400)
        self.db = Database()

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Filter
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filter:"))
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Today", "Yesterday", "Last 7 days", "Last 30 days", "All"])
        self.filter_combo.currentIndexChanged.connect(self.load_history)
        filter_layout.addWidget(self.filter_combo)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Time", "Event", "Duration"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # Load initial
        self.load_history()

    def load_history(self):
        filter_text = self.filter_combo.currentText()
        days = 1
        if filter_text == "Today":
            days = 1
        elif filter_text == "Yesterday":
            days = 2
        elif filter_text == "Last 7 days":
            days = 7
        elif filter_text == "Last 30 days":
            days = 30
        else: # All
            days = 3650  # 10 years

        history = Statistics.get_history(days)
        self.table.setRowCount(len(history))
        for i, row in enumerate(history):
            time_item = QTableWidgetItem(row['time'].replace('T', ' ')[:19])
            event_item = QTableWidgetItem(row['event'])
            duration_str = f"{row['duration']:.0f} sec" if row['duration'] is not None else "--"
            if row['duration'] and row['duration'] >= 60:
                duration_str = f"{row['duration']//60} min {row['duration']%60:.0f} sec"
            duration_item = QTableWidgetItem(duration_str)
            self.table.setItem(i, 0, time_item)
            self.table.setItem(i, 1, event_item)
            self.table.setItem(i, 2, duration_item)