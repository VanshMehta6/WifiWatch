import json
import os
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QComboBox, QLineEdit, QCheckBox,
                               QPushButton, QGroupBox, QFormLayout, QSpinBox)
from PySide6.QtCore import Signal
import winreg

CONFIG_FILE = "config.json"

class SettingsManager:
    def __init__(self):
        self.defaults = {
            'interval': 2,
            'ping_server': '8.8.8.8',
            'notify_disconnect': True,
            'notify_reconnect': True,
            'notify_high_latency': False,
            'start_with_windows': False,
            'thresholds': {'excellent': 50, 'good': 100, 'high': 200}
        }
        self._settings = self.defaults.copy()
        self.load_settings()

    def load_settings(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                    for key, value in data.items():
                        if key in self._settings:
                            if key == 'thresholds':
                                self._settings[key].update(value)
                            else:
                                self._settings[key] = value
            except Exception as e:
                print(f"Error loading config: {e}")

    def save_settings(self):
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(self._settings, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get(self, key, default=None):
        return self._settings.get(key, default)

    def set(self, key, value):
        self._settings[key] = value

class SettingsWindow(QMainWindow):
    settings_saved = Signal()

    def __init__(self, settings_manager):
        super().__init__()
        self.settings = settings_manager
        self.setWindowTitle("Settings")
        self.setGeometry(300, 300, 450, 400)
        self.setup_ui()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Monitoring
        group1 = QGroupBox("Monitoring")
        form1 = QFormLayout()
        self.interval_combo = QComboBox()
        self.interval_combo.addItems(["2 seconds", "5 seconds", "10 seconds", "30 seconds"])
        form1.addRow("Interval:", self.interval_combo)

        self.ping_server_edit = QLineEdit()
        form1.addRow("Ping Server:", self.ping_server_edit)
        group1.setLayout(form1)
        layout.addWidget(group1)

        # Thresholds
        group2 = QGroupBox("Ping Thresholds (ms)")
        form2 = QFormLayout()
        self.excellent_spin = QSpinBox()
        self.excellent_spin.setRange(10, 500)
        form2.addRow("Excellent (<):", self.excellent_spin)

        self.good_spin = QSpinBox()
        self.good_spin.setRange(10, 500)
        form2.addRow("Good (<):", self.good_spin)

        self.high_spin = QSpinBox()
        self.high_spin.setRange(10, 500)
        form2.addRow("High (<):", self.high_spin)

        group2.setLayout(form2)
        layout.addWidget(group2)

        # Notifications
        group3 = QGroupBox("Notifications")
        form3 = QFormLayout()
        self.notify_disconnect = QCheckBox()
        form3.addRow("Internet disconnected:", self.notify_disconnect)
        self.notify_reconnect = QCheckBox()
        form3.addRow("Internet restored:", self.notify_reconnect)
        self.notify_high_latency = QCheckBox()
        form3.addRow("High latency:", self.notify_high_latency)
        group3.setLayout(form3)
        layout.addWidget(group3)

        # Startup
        group4 = QGroupBox("Startup")
        form4 = QFormLayout()
        self.start_with_windows = QCheckBox()
        form4.addRow("Start with Windows:", self.start_with_windows)
        group4.setLayout(form4)
        layout.addWidget(group4)

        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.close)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        # Load current settings
        self.load_values()

    def load_values(self):
        """Load current settings into the UI controls."""
        interval = self.settings.get('interval', 2)
        self.interval_combo.setCurrentIndex({2:0, 5:1, 10:2, 30:3}.get(interval, 0))
        self.ping_server_edit.setText(self.settings.get('ping_server', '8.8.8.8'))

        thresholds = self.settings.get('thresholds', {})
        self.excellent_spin.setValue(thresholds.get('excellent', 50))
        self.good_spin.setValue(thresholds.get('good', 100))
        self.high_spin.setValue(thresholds.get('high', 200))

        self.notify_disconnect.setChecked(self.settings.get('notify_disconnect', True))
        self.notify_reconnect.setChecked(self.settings.get('notify_reconnect', True))
        self.notify_high_latency.setChecked(self.settings.get('notify_high_latency', False))
        self.start_with_windows.setChecked(self.settings.get('start_with_windows', False))

    def showEvent(self, event):
        # Reload values every time the window is shown (in case settings changed elsewhere)
        self.load_values()
        super().showEvent(event)

    def save_settings(self):
        # Read interval
        interval_text = self.interval_combo.currentText()
        interval = int(interval_text.split()[0])
        self.settings.set('interval', interval)

        self.settings.set('ping_server', self.ping_server_edit.text().strip())

        thresholds = {
            'excellent': self.excellent_spin.value(),
            'good': self.good_spin.value(),
            'high': self.high_spin.value()
        }
        self.settings.set('thresholds', thresholds)

        self.settings.set('notify_disconnect', self.notify_disconnect.isChecked())
        self.settings.set('notify_reconnect', self.notify_reconnect.isChecked())
        self.settings.set('notify_high_latency', self.notify_high_latency.isChecked())

        start = self.start_with_windows.isChecked()
        self.settings.set('start_with_windows', start)
        self.set_startup_registry(start)

        self.settings.save_settings()
        self.settings_saved.emit()
        self.close()

    def set_startup_registry(self, enable):
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        app_name = "WiFiWatch"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
            if enable:
                import sys, os
                exe_path = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath("main.py")
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, f'"{exe_path}"')
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as e:
            print(f"Registry error: {e}")