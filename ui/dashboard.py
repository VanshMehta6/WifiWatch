import sys
from datetime import datetime, timedelta
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QPushButton, QFrame, QProgressBar,
                               QDialog, QMessageBox)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.dates import DateFormatter, AutoDateLocator

from core.monitor import NetworkMonitor
from core.statistics import Statistics
from core.speedtest import SpeedTestThread
from database.database import Database
from ui.history import HistoryWindow
from ui.settings import SettingsWindow


class DashboardWindow(QMainWindow):
    status_signal = Signal(str)
    ping_signal = Signal(float)

    def __init__(self, settings, notifier):
        super().__init__()
        self.settings = settings
        self.notifier = notifier

        self.monitor = NetworkMonitor(settings)
        self.db = Database()

        self.history_window = None
        self.settings_window = None
        self.speed_thread = None

        # --- UI Setup ---
        self.setWindowTitle("WiFiWatch")
        self.setGeometry(50, 50, 750, 630)   # slightly taller for speed test status
        self.setMinimumSize(650, 530)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(8)

        # Title
        title = QLabel("WiFiWatch")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        layout.addWidget(title, alignment=Qt.AlignCenter)

        # Status
        status_frame = QFrame()
        status_frame.setFrameShape(QFrame.StyledPanel)
        status_layout = QHBoxLayout(status_frame)
        self.status_label = QLabel("● CONNECTED")
        self.status_label.setFont(QFont("Arial", 16))
        self.status_label.setStyleSheet("color: green;")
        status_layout.addWidget(self.status_label, alignment=Qt.AlignCenter)
        layout.addWidget(status_frame)

        # Latency + Network in a horizontal layout
        info_layout = QHBoxLayout()
        self.latency_label = QLabel("Latency: -- ms")
        self.latency_label.setFont(QFont("Arial", 14))
        self.net_label = QLabel("Network: --")
        info_layout.addWidget(self.latency_label)
        info_layout.addWidget(self.net_label)
        info_layout.addStretch()
        layout.addLayout(info_layout)

        # Quality Score
        quality_frame = QFrame()
        quality_layout = QHBoxLayout(quality_frame)
        quality_label = QLabel("Quality:")
        self.quality_progress = QProgressBar()
        self.quality_progress.setRange(0, 100)
        self.quality_progress.setValue(0)
        self.quality_progress.setFormat("--%")
        self.quality_progress.setFixedWidth(200)
        quality_layout.addWidget(quality_label)
        quality_layout.addWidget(self.quality_progress)
        quality_layout.addStretch()
        layout.addWidget(quality_frame)

        # Graph
        self.figure = Figure(figsize=(5, 2.5), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_ylim(0, 200)
        self.ax.set_ylabel("Ping (ms)")
        self.ax.grid(True)
        self.ax.xaxis.set_major_formatter(DateFormatter('%H:%M:%S'))
        self.ax.xaxis.set_major_locator(AutoDateLocator())
        self.figure.autofmt_xdate(rotation=30)
        self.figure.tight_layout()
        layout.addWidget(self.canvas)

        # Stats
        stats_frame = QFrame()
        stats_layout = QHBoxLayout(stats_frame)
        self.uptime_label = QLabel("Uptime: --%")
        self.outages_label = QLabel("Outages: --")
        self.avg_ping_label = QLabel("Avg Ping: -- ms")
        stats_layout.addWidget(self.uptime_label)
        stats_layout.addWidget(self.outages_label)
        stats_layout.addWidget(self.avg_ping_label)
        layout.addWidget(stats_frame)

        # Speed Test Status
        self.speed_status_label = QLabel("")
        self.speed_status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.speed_status_label)

        # Buttons
        btn_layout = QHBoxLayout()
        hist_btn = QPushButton("History")
        hist_btn.clicked.connect(self.show_history)
        stats_btn = QPushButton("Statistics")
        stats_btn.clicked.connect(self.show_detailed_stats)
        settings_btn = QPushButton("Settings")
        settings_btn.clicked.connect(self.show_settings)
        self.speed_btn = QPushButton("Speed Test")
        self.speed_btn.clicked.connect(self.run_speed_test)
        btn_layout.addWidget(hist_btn)
        btn_layout.addWidget(stats_btn)
        btn_layout.addWidget(settings_btn)
        btn_layout.addWidget(self.speed_btn)
        layout.addLayout(btn_layout)

        # --- Connect signals ---
        self.monitor.status_changed.connect(self.update_status)
        self.monitor.ping_updated.connect(self.update_ping)
        self.monitor.network_info_updated.connect(self.update_network_info)
        self.monitor.outage_started.connect(self.on_outage_start)
        self.monitor.outage_ended.connect(self.on_outage_end)
        self.monitor.high_latency_started.connect(self.on_high_latency_start)
        self.monitor.high_latency_ended.connect(self.on_high_latency_end)

        # --- Start monitor ---
        self.monitor.start_monitoring()

        # --- Timer for stats and graph ---
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_stats_and_graph)
        self.update_timer.start(5000)

        # Forward signals for tray
        self.status_signal.connect(lambda s: None)
        self.ping_signal.connect(lambda p: None)

    # ====================== Signal Handlers ======================

    def update_status(self, status):
        if status == 'online':
            self.status_label.setText("● INTERNET CONNECTED")
            self.status_label.setStyleSheet("color: green;")
        elif status == 'unstable':
            self.status_label.setText("● UNSTABLE")
            self.status_label.setStyleSheet("color: orange;")
        elif status == 'offline':
            self.status_label.setText("● DISCONNECTED")
            self.status_label.setStyleSheet("color: red;")
        elif status == 'wifi_disconnected':
            self.status_label.setText("● WIFI DISCONNECTED")
            self.status_label.setStyleSheet("color: gray;")
        else:
            self.status_label.setText("● UNKNOWN")
            self.status_label.setStyleSheet("color: gray;")
        self.status_signal.emit(status)

    def update_ping(self, latency):
        if latency > 0:
            self.latency_label.setText(f"Latency: {latency:.0f} ms")
            self.ping_signal.emit(latency)
        else:
            self.latency_label.setText("Latency: -- ms")
            self.ping_signal.emit(-1)

    def update_network_info(self, info):
        ssid = info.get('ssid', 'Unknown')
        ip = info.get('ip', '')
        gateway = info.get('gateway', '')
        self.net_label.setText(f"Network: {ssid}  |  IP: {ip}  |  Gateway: {gateway}")

    def on_outage_start(self, timestamp):
        if self.settings.get('notify_disconnect', True):
            self.notifier.notify("Internet connection lost", f"Outage started at {timestamp}")

    def on_outage_end(self, timestamp, duration):
        if self.settings.get('notify_reconnect', True):
            self.notifier.notify("Internet restored", f"Downtime: {duration:.0f} seconds")

    def on_high_latency_start(self, timestamp):
        pass

    def on_high_latency_end(self, timestamp, duration):
        pass

    # ====================== Stats and Graph Update ======================

    def update_stats_and_graph(self):
        try:
            # Stats
            stats = Statistics.get_today_stats()
            self.uptime_label.setText(f"Uptime: {stats['uptime']}%")
            self.outages_label.setText(f"Outages: {stats['outages']}")
            self.avg_ping_label.setText(f"Avg Ping: {stats['avg_ping']} ms")

            # Quality
            score = self.db.get_latest_quality_score()
            if score is not None:
                self.quality_progress.setValue(score)
                self.quality_progress.setFormat(f"{score}%")
            else:
                self.quality_progress.setValue(0)
                self.quality_progress.setFormat("--%")

            # Graph – last 5 minutes
            since = (datetime.now() - timedelta(minutes=5)).isoformat()
            samples = self.db.get_ping_samples_since(since)
            if samples:
                times = [datetime.fromisoformat(s[0]) for s in samples]
                pings = [s[1] for s in samples]

                self.ax.clear()
                self.ax.plot(times, pings, marker='o', linestyle='-', markersize=3)
                max_ping = max(pings) if pings else 200
                self.ax.set_ylim(0, max(200, max_ping + 20))
                self.ax.set_ylabel("Ping (ms)")
                self.ax.grid(True)
                self.ax.xaxis.set_major_formatter(DateFormatter('%H:%M:%S'))
                self.ax.xaxis.set_major_locator(AutoDateLocator())
                self.figure.autofmt_xdate(rotation=30)
                self.figure.tight_layout()
                self.canvas.draw()
            else:
                self.ax.clear()
                self.ax.set_ylim(0, 200)
                self.ax.set_ylabel("Ping (ms)")
                self.ax.grid(True)
                self.figure.tight_layout()
                self.canvas.draw()

        except Exception as e:
            print(f"[Dashboard] update_stats_and_graph error: {e}")

    # ====================== Speed Test ======================

    def run_speed_test(self):
        if self.speed_thread and self.speed_thread._running:
            return

        self.speed_btn.setEnabled(False)
        self.speed_status_label.setText("Running speed test, please wait...")
        self.speed_thread = SpeedTestThread()
        self.speed_thread.finished.connect(self.on_speed_test_done)
        self.speed_thread.error.connect(self.on_speed_test_error)
        self.speed_thread.start()

    def on_speed_test_done(self, result):
        self.speed_btn.setEnabled(True)
        self.speed_status_label.setText("")
        # Show result in a dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Speed Test Result")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(f"📥 Download: {result['download']} Mbps"))
        layout.addWidget(QLabel(f"📤 Upload: {result['upload']} Mbps"))
        layout.addWidget(QLabel(f"📶 Ping: {result['ping']} ms"))
        btn = QPushButton("OK")
        btn.clicked.connect(dialog.accept)
        layout.addWidget(btn)
        dialog.exec()

    def on_speed_test_error(self, error_msg):
        self.speed_btn.setEnabled(True)
        self.speed_status_label.setText("")
        QMessageBox.warning(self, "Speed Test Error", f"Failed to run speed test:\n{error_msg}")

    # ====================== Window Management ======================

    def show_history(self):
        if self.history_window is None:
            self.history_window = HistoryWindow()
        self.history_window.show()
        self.history_window.raise_()

    def show_detailed_stats(self):
        from ui.statistics_dialog import StatisticsDialog
        dialog = StatisticsDialog(self)
        dialog.exec()

    def show_settings(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self.settings)
            self.settings_window.settings_saved.connect(self.on_settings_saved)
        self.settings_window.show()
        self.settings_window.raise_()

    def on_settings_saved(self):
        self.monitor.stop_monitoring()
        self.monitor.start_monitoring()

    def closeEvent(self, event):
        self.update_timer.stop()
        self.monitor.stop_monitoring()
        self.db.close()
        event.accept()