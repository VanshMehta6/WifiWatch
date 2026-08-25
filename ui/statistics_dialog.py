from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt
from core.statistics import Statistics

class StatisticsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Today's Statistics")
        self.setFixedSize(350, 250)

        self.layout = QVBoxLayout(self)
        self.layout.addWidget(QLabel("<b>Daily Summary</b>"), alignment=Qt.AlignCenter)

        # Create labels for each stat
        self.stat_labels = {}
        fields = [
            ('Uptime', 'uptime'),
            ('Downtime (minutes)', 'downtime_minutes'),
            ('Outages', 'outages'),
            ('Average Ping (ms)', 'avg_ping'),
            ('Best Ping (ms)', 'best_ping'),
            ('Worst Ping (ms)', 'worst_ping')
        ]
        for display, key in fields:
            label = QLabel()
            self.layout.addWidget(label)
            self.stat_labels[key] = label

        # Close button
        btn = QPushButton("Close")
        btn.clicked.connect(self.accept)
        self.layout.addWidget(btn, alignment=Qt.AlignCenter)

        # Update stats on first show
        self.update_stats()

    def update_stats(self):
        """Fetch fresh stats from the database."""
        stats = Statistics.get_today_stats()
        mapping = [
            ('uptime', f"{stats['uptime']}%"),
            ('downtime_minutes', f"{stats['downtime_minutes']} minutes"),
            ('outages', f"{stats['outages']}"),
            ('avg_ping', f"{stats['avg_ping']} ms"),
            ('best_ping', f"{stats['best_ping']} ms"),
            ('worst_ping', f"{stats['worst_ping']} ms"),
        ]
        for key, value in mapping:
            self.stat_labels[key].setText(f"{key.replace('_', ' ').title()}: {value}")

    def showEvent(self, event):
        # Refresh data every time the dialog is opened
        self.update_stats()
        super().showEvent(event)