import threading
import time
from datetime import datetime
from PySide6.QtCore import QObject, Signal
from core.network import ping_host, get_wifi_info, get_ip_gateway
from database.database import Database
from core.statistics import Statistics

class NetworkMonitor(QObject):
    status_changed = Signal(str)
    ping_updated = Signal(float)
    network_info_updated = Signal(dict)
    outage_started = Signal(str)
    outage_ended = Signal(str, float)
    high_latency_started = Signal(str)
    high_latency_ended = Signal(str, float)

    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.db = Database()
        self.running = False
        self.outage_start = None
        self.high_latency_start = None
        self._monitor_thread = None
        self.ping_history = []      # stores ping values or None for timeouts
        self.last_status = 'unknown'
        self.consecutive_high = 0

    def start_monitoring(self):
        if self.running:
            return
        self.running = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def stop_monitoring(self):
        self.running = False
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2)

    def _monitor_loop(self):
        interval = self.settings.get('interval', 2)
        internet_host = self.settings.get('ping_server', '8.8.8.8')
        thresholds = self.settings.get('thresholds', {'excellent': 50, 'good': 100, 'high': 200})
        self.last_status = 'unknown'

        while self.running:
            try:
                # 1. Get network info
                wifi_info = get_wifi_info()
                ip, gateway = get_ip_gateway()
                net_info = {
                    'ssid': wifi_info.get('ssid', 'Unknown'),
                    'ip': ip if ip else 'None',
                    'gateway': gateway if gateway else 'None',
                    'interface': wifi_info.get('interface', 'Wi-Fi')
                }
                self.network_info_updated.emit(net_info)

                # 2. Check gateway
                if not gateway:
                    # No gateway => no network interface active
                    status = 'wifi_disconnected'
                    latency = None
                    self.ping_updated.emit(-1)
                else:
                    # Ping gateway
                    gateway_ping = ping_host(gateway, timeout=2)
                    if gateway_ping is None:
                        # Gateway unreachable -> Wi-Fi connected but local network issue
                        status = 'wifi_disconnected'
                        latency = None
                        self.ping_updated.emit(-1)
                    else:
                        # Gateway reachable -> ping internet
                        internet_ping = ping_host(internet_host, timeout=2)
                        if internet_ping is None:
                            status = 'offline'
                            latency = None
                            self.ping_updated.emit(-1)
                        else:
                            latency = internet_ping
                            self.ping_updated.emit(latency)
                            if latency < thresholds['good']:
                                status = 'online'
                            elif latency < thresholds['high']:
                                status = 'online'   # still connected, but maybe we can call it 'unstable'? We'll keep 'online'
                            else:
                                status = 'unstable'

                # 3. Update ping history for quality scoring (only valid pings, but we store None for failures)
                self.ping_history.append(latency)   # None if no internet
                if len(self.ping_history) > 20:
                    self.ping_history.pop(0)

                # 4. Outage detection (based on internet connectivity)
                if status in ('offline', 'wifi_disconnected'):
                    if self.outage_start is None:
                        self.outage_start = datetime.now().isoformat()
                        self.outage_started.emit(self.outage_start)
                        self.db.insert_event(self.outage_start, 'outage_start', latency, 0, net_info['ssid'])
                else:
                    if self.outage_start is not None:
                        end_time = datetime.now()
                        duration = (end_time - datetime.fromisoformat(self.outage_start)).total_seconds()
                        self.outage_ended.emit(end_time.isoformat(), duration)
                        self.db.insert_event(end_time.isoformat(), 'outage_end', latency, 0, net_info['ssid'])
                        self.db.insert_event(end_time.isoformat(), 'recovery', latency, 0, net_info['ssid'])
                        self.outage_start = None

                # 5. High latency detection (only when connected)
                if status == 'online' or status == 'unstable':
                    high_threshold = thresholds.get('high', 200)
                    if latency is not None and latency > high_threshold:
                        self.consecutive_high += 1
                        if self.high_latency_start is None and self.consecutive_high >= 2:
                            self.high_latency_start = datetime.now().isoformat()
                            self.high_latency_started.emit(self.high_latency_start)
                            self.db.insert_event(self.high_latency_start, 'high_latency_start', latency, 0, net_info['ssid'])
                            if self.settings.get('notify_high_latency', False):
                                from notifications.notifier import Notifier
                                Notifier().notify("High latency detected", f"Ping: {latency:.0f} ms")
                    else:
                        if self.high_latency_start is not None:
                            end_time = datetime.now()
                            duration = (end_time - datetime.fromisoformat(self.high_latency_start)).total_seconds()
                            self.high_latency_ended.emit(end_time.isoformat(), duration)
                            self.db.insert_event(end_time.isoformat(), 'high_latency_end', latency, 0, net_info['ssid'])
                            self.high_latency_start = None
                        self.consecutive_high = 0
                else:
                    # Reset high latency if disconnected
                    if self.high_latency_start is not None:
                        end_time = datetime.now()
                        duration = (end_time - datetime.fromisoformat(self.high_latency_start)).total_seconds()
                        self.high_latency_ended.emit(end_time.isoformat(), duration)
                        self.db.insert_event(end_time.isoformat(), 'high_latency_end', latency, 0, net_info['ssid'])
                        self.high_latency_start = None
                    self.consecutive_high = 0

                # 6. Log ping sample (only valid pings)
                if latency is not None:
                    self.db.insert_ping_sample(datetime.now().isoformat(), latency)

                # 7. Quality score
                if len(self.ping_history) > 5:
                    quality = Statistics.compute_quality(self.ping_history)
                    self.db.insert_quality_score(datetime.now().isoformat(), quality)

                # 8. Emit status change signal
                if status != self.last_status:
                    self.status_changed.emit(status)
                    self.last_status = status

                time.sleep(interval)

            except Exception as e:
                print(f"Monitor loop error: {e}")
                time.sleep(interval)