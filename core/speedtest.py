import threading
import speedtest
from PySide6.QtCore import QObject, Signal

class SpeedTestThread(QObject):
    finished = Signal(dict)   # emits dict with download, upload, ping
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self._thread = None
        self._running = False

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_test, daemon=True)
        self._thread.start()

    def _run_test(self):
        try:
            st = speedtest.Speedtest()
            st.get_best_server()
            download = st.download() / 1_000_000   # Mbps
            upload = st.upload() / 1_000_000
            ping = st.results.ping
            result = {
                'download': round(download, 2),
                'upload': round(upload, 2),
                'ping': round(ping, 1)
            }
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self._running = False