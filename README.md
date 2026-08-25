# WiFiWatch

**Internet Connectivity Monitoring Tool for Windows**

WiFiWatch is a lightweight desktop application that continuously monitors your Wi‑Fi and internet connection.  
It detects outages, logs their duration, measures latency, distinguishes between local network and internet problems, and presents a clear history of your connection reliability.

---

## ✨ Features

- **Live Status** – Colour‑coded indicator:  
  🟢 Connected, 🟡 Unstable, 🔴 No Internet, ⚪ Wi‑Fi Disconnected.

- **Multi‑Level Ping** – Pings your gateway first, then an internet target (e.g. `8.8.8.8`).  
  This lets you know whether the problem is in your local network or with your ISP.

- **Latency & Packet Loss** – Measures ping round‑trip time and calculates packet loss from failed pings.

- **Network Information** – Displays SSID, local IP address, default gateway, and network interface.

- **Connection Quality Score** – 0–100% score based on recent latency and packet loss.

- **Live Graph** – Plots ping values over the last 5 minutes with formatted time labels.

- **Outage Detection** – Records the start, end, and duration of every outage.

- **Daily Statistics** – Uptime %, total downtime (minutes), number of outages, average/best/worst ping for today.

- **History** – Table of all outages and high‑latency events; filter by Today, Yesterday, Last 7/30 days.

- **Windows Notifications** – Toast alerts for disconnect, reconnect, and high latency (each togglable).

- **System Tray** – Runs in the background; coloured icon updates with status; right‑click to show/hide or quit; hover to see current ping.

- **Speed Test** – One‑click speed test measuring download, upload, and ping (uses `speedtest-cli`).

- **Settings** – Configure monitoring interval, ping target, latency thresholds, notification preferences, and enable **Start with Windows**.

- **Persistent Configuration** – Settings are saved to `config.json` and reloaded on startup.

- **Local Database** – All event logs and ping samples are stored in SQLite (`wifiwatch.db`) for offline analysis.

---

## 🚀 Getting Started

### Prerequisites
- Windows 10 / 11
- Python 3.13 (tested; other versions may work depending on dependencies)
- Active internet connection for first‑run (for speed test library download)

### Installation

1. **Clone the repository**  
   ```bash
   git clone https://github.com/yourusername/WiFiWatch.git
   cd WiFiWatch
   ```

2. **Create a virtual environment (recommended)**  
   ```bash
   python -m venv .venv
   .venv\Scripts\activate      # On Windows
   ```

3. **Install dependencies**  
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**  
   ```bash
   python main.py
   ```

The main dashboard will appear, and a green circle icon will show in the system tray.

---

## ⚙️ Configuration

All settings are stored in `config.json` (created automatically). You can also adjust them via the **Settings** window.

| Setting | Description |
|---------|-------------|
| **Monitoring Interval** | How often to ping (2, 5, 10, or 30 seconds). |
| **Ping Server** | The internet target to ping (e.g., `8.8.8.8`). |
| **Thresholds** | Latency values (in ms) that define Excellent, Good, and High latency. |
| **Notifications** | Toggle alerts for disconnect, reconnect, and high latency. |
| **Start with Windows** | Add WiFiWatch to the Windows startup registry (user level). |

---

## 📁 Project Structure

```
WiFiWatch/
├── main.py                     # Entry point; sets up app, tray, and event loop
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── LICENSE                     # MIT License
├── config.json                 # Persistent settings (auto‑generated)
├── wifiwatch.db                # SQLite database (auto‑generated)
│
├── core/
│   ├── monitor.py              # NetworkMonitor – ping loop, status detection
│   ├── network.py              # ping_host, ping_gateway, get_wifi_info, get_ip_gateway
│   ├── statistics.py           # Daily stats, history, quality score
│   └── speedtest.py            # Speed test thread
│
├── database/
│   └── database.py             # SQLite wrapper with auto‑reconnect
│
├── ui/
│   ├── dashboard.py            # Main window with graph and live updates
│   ├── history.py              # History table with filters
│   ├── settings.py             # Settings window with JSON persistence
│   └── statistics_dialog.py    # Pop‑up for today’s stats
│
└── notifications/
    └── notifier.py             # Windows toast notifications via plyer
```

---

## 🛠 Technology Stack

| Component          | Technology |
|--------------------|------------|
| Language           | Python 3.13 |
| GUI                | PySide6 (Qt for Python) |
| Graphing           | Matplotlib |
| Database           | SQLite (built‑in) |
| Networking         | `subprocess` + `socket` (system ping) |
| Speed Test         | `speedtest-cli` |
| Notifications      | `plyer` |
| Packaging          | PyInstaller (optional) |

---

## 🔧 How It Works

1. **Every monitoring interval** (e.g., 2 seconds), the application:
   - Retrieves Wi‑Fi SSID, IP, and gateway.
   - Pings the default gateway (to check local network).
   - Pings the configured internet target (to check internet).
   - Determines the final status based on both pings.
   - Logs ping samples and quality scores.

2. **Outage detection** occurs when the internet ping fails while the gateway is reachable. The start time is recorded, and when it recovers, the duration is calculated.

3. **High latency** is detected when the ping exceeds the “High” threshold for two consecutive samples.

4. **The dashboard** updates live via signals; the graph and statistics refresh every 5 seconds.

5. **Speed test** runs in a separate thread and displays results in a popup.

6. **All events** are stored in the SQLite database for later review in the History window.

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more information.

---

## 🙏 Acknowledgements

- [PySide6](https://doc.qt.io/qtforpython/) – Qt bindings for Python.
- [Matplotlib](https://matplotlib.org/) – Plotting library.
- [plyer](https://github.com/kivy/plyer) – Cross‑platform notifications.
- [speedtest-cli](https://github.com/sivel/speedtest-cli) – Speed test library.

---

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request for any improvements.

---

## 💬 Support

If you encounter any problems, please [open an issue](https://github.com/yourusername/WiFiWatch/issues).

---

**WiFiWatch** – Know when your internet fails, how long, and why.