import sqlite3
import os

class Database:
    DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'wifiwatch.db')

    def __init__(self):
        self.conn = None
        self._init_db()

    def _init_db(self):
        self.conn = sqlite3.connect(self.DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                ping REAL,
                packet_loss REAL,
                network_name TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ping_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                ping REAL NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quality_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                score INTEGER NOT NULL
            )
        ''')
        self.conn.commit()

    def _ensure_connection(self):
        if self.conn is None:
            self._init_db()

    def insert_event(self, timestamp, event_type, ping=None, packet_loss=None, network_name=None):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO events (timestamp, event_type, ping, packet_loss, network_name)
            VALUES (?, ?, ?, ?, ?)
        ''', (timestamp, event_type, ping, packet_loss, network_name))
        self.conn.commit()

    def insert_ping_sample(self, timestamp, ping):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO ping_samples (timestamp, ping)
            VALUES (?, ?)
        ''', (timestamp, ping))
        self.conn.commit()

    def insert_quality_score(self, timestamp, score):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO quality_scores (timestamp, score)
            VALUES (?, ?)
        ''', (timestamp, score))
        self.conn.commit()

    def get_events_by_date(self, date):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM events WHERE date(timestamp) = date(?)
        ''', (date,))
        return [dict(row) for row in cursor.fetchall()]

    def get_events_since(self, since):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM events WHERE timestamp >= ?
        ''', (since,))
        return [dict(row) for row in cursor.fetchall()]

    def get_ping_samples_since(self, since, limit=300):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT timestamp, ping FROM ping_samples
            WHERE timestamp >= ?
            ORDER BY timestamp ASC
            LIMIT ?
        ''', (since, limit))
        return [(row['timestamp'], row['ping']) for row in cursor.fetchall()]

    def get_latest_quality_score(self):
        self._ensure_connection()
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT score FROM quality_scores
            ORDER BY timestamp DESC LIMIT 1
        ''')
        row = cursor.fetchone()
        return row['score'] if row else None

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None