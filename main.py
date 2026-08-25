import sys
import traceback
import os
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QBrush
from PySide6.QtCore import Qt, QTimer
from ui.dashboard import DashboardWindow
from ui.settings import SettingsManager
from notifications.notifier import Notifier

print("=== WiFiWatch Starting ===")
print(f"Python version: {sys.version}")
print(f"Current directory: {os.getcwd()}")

class WiFiWatchApp:
    def __init__(self):
        print("   Creating QApplication...")
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        print("   QApplication created.")
        
        print("   Creating settings...")
        self.settings = SettingsManager()
        print("   Settings created.")
        
        print("   Creating notifier...")
        self.notifier = Notifier()
        print("   Notifier created.")
        
        print("   Creating dashboard...")
        self.dashboard = DashboardWindow(self.settings, self.notifier)
        print("   Dashboard created.")
        
        print("   Showing dashboard...")
        self.dashboard.show()
        self.dashboard.raise_()
        self.dashboard.activateWindow()
        print(f"   Dashboard visible: {self.dashboard.isVisible()}")
        print(f"   Dashboard geometry: {self.dashboard.geometry()}")
        
        print("   Setting up tray...")
        self.setup_tray()
        print("   Tray setup complete.")

    def create_tray_icon(self, color=QColor(0, 200, 0)):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(8, 8, 48, 48)
        painter.end()
        return QIcon(pixmap)

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self.dashboard)
        self.tray_icon.setIcon(self.create_tray_icon())
        tray_menu = QMenu()
        show_action = QAction("Show/Hide", self.dashboard)
        show_action.triggered.connect(self.toggle_dashboard)
        tray_menu.addAction(show_action)
        quit_action = QAction("Quit", self.dashboard)
        quit_action.triggered.connect(self.quit_app)
        tray_menu.addAction(quit_action)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        print(f"   Tray icon visible: {self.tray_icon.isVisible()}")
        self.dashboard.status_signal.connect(self.update_tray_status)
        self.dashboard.ping_signal.connect(self.update_tray_ping)

    def toggle_dashboard(self):
        if self.dashboard.isVisible():
            self.dashboard.hide()
        else:
            self.dashboard.show()
            self.dashboard.raise_()
            self.dashboard.activateWindow()

    def update_tray_status(self, status):
        color_map = {
            'online': QColor(0, 200, 0),
            'unstable': QColor(255, 200, 0),
            'offline': QColor(255, 0, 0),
            'wifi_disconnected': QColor(128, 128, 128)
        }
        color = color_map.get(status, QColor(0, 200, 0))
        self.tray_icon.setIcon(self.create_tray_icon(color))

    def update_tray_ping(self, ping):
        if ping and ping > 0:
            self.tray_icon.setToolTip(f"WiFiWatch\nPing: {ping:.0f} ms")
        else:
            self.tray_icon.setToolTip("WiFiWatch\nNo connection")

    def quit_app(self):
        print("Quitting app...")
        self.dashboard.close()
        self.app.quit()

    def run(self):
        print("   Entering event loop...")
        print("   (Press Ctrl+C to stop)")
        exit_code = self.app.exec()
        print(f"   Event loop exited with code: {exit_code}")
        input("Press Enter to exit...")
        sys.exit(exit_code)

if __name__ == "__main__":
    try:
        print("Creating WiFiWatchApp instance...")
        app = WiFiWatchApp()
        print("Running app...")
        app.run()
    except Exception as e:
        print("=== CRASH REPORT ===")
        traceback.print_exc()
        input("\nPress Enter to exit...")