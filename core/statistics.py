from database.database import Database
from datetime import datetime, timedelta

class Statistics:
    @staticmethod
    def get_today_stats():
        db = Database()
        today = datetime.now().date().isoformat()
        events = db.get_events_by_date(today)
        total_seconds = 86400
        outages = 0
        downtime_seconds = 0
        last_outage_start = None
        ping_samples = [e['ping'] for e in events if e['ping'] and e['ping'] > 0]
        avg_ping = sum(ping_samples)/len(ping_samples) if ping_samples else 0
        best_ping = min(ping_samples) if ping_samples else 0
        worst_ping = max(ping_samples) if ping_samples else 0

        for e in events:
            if e['event_type'] == 'outage_start':
                outages += 1
                last_outage_start = datetime.fromisoformat(e['timestamp'])
            elif e['event_type'] == 'outage_end' and last_outage_start:
                end = datetime.fromisoformat(e['timestamp'])
                downtime_seconds += (end - last_outage_start).total_seconds()
                last_outage_start = None

        uptime_percent = 100 - (downtime_seconds / total_seconds * 100) if total_seconds else 100

        return {
            'uptime': round(uptime_percent, 1),
            'downtime_minutes': round(downtime_seconds / 60, 1),
            'outages': outages,
            'avg_ping': round(avg_ping, 1),
            'best_ping': round(best_ping, 1),
            'worst_ping': round(worst_ping, 1)
        }

    @staticmethod
    def get_history(days=1):
        db = Database()
        since = (datetime.now() - timedelta(days=days)).isoformat()
        events = db.get_events_since(since)
        history = []
        for e in events:
            if e['event_type'] in ('outage_start', 'outage_end', 'high_latency_start', 'high_latency_end'):
                history.append({
                    'time': e['timestamp'],
                    'event': e['event_type'],
                    'ping': e['ping']
                })
        result = []
        i = 0
        while i < len(history):
            ev = history[i]
            if ev['event'] in ('outage_start', 'high_latency_start'):
                start_time = datetime.fromisoformat(ev['time'])
                event_name = 'Internet Lost' if ev['event'] == 'outage_start' else 'High Latency'
                duration = None
                j = i+1
                while j < len(history):
                    if history[j]['event'] == ('outage_end' if ev['event'] == 'outage_start' else 'high_latency_end'):
                        end_time = datetime.fromisoformat(history[j]['time'])
                        duration = (end_time - start_time).total_seconds()
                        break
                    j += 1
                result.append({
                    'time': start_time.isoformat(),
                    'event': event_name,
                    'duration': duration,
                    'ping': ev['ping']
                })
                if duration is not None:
                    i = j
                else:
                    i += 1
            else:
                i += 1
        return result

    @staticmethod
    def compute_quality(ping_history):
        """Compute quality score based on recent pings (None = timeout)."""
        valid_pings = [p for p in ping_history if p is not None]
        if not valid_pings:
            return 0
        avg = sum(valid_pings) / len(valid_pings)
        loss_percent = (len(ping_history) - len(valid_pings)) / len(ping_history) * 100

        # Latency score
        if avg < 50:
            lat_score = 100
        elif avg < 100:
            lat_score = 80
        elif avg < 200:
            lat_score = 60
        else:
            lat_score = 40

        # Loss score
        if loss_percent < 2:
            loss_score = 100
        elif loss_percent < 5:
            loss_score = 70
        else:
            loss_score = 40

        # Weighted (70% latency, 30% loss)
        score = (lat_score * 0.7) + (loss_score * 0.3)
        return int(score)