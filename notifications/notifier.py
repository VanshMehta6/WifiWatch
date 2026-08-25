from plyer import notification

class Notifier:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def notify(self, title, message, duration=3):
        try:
            notification.notify(
                title=title,
                message=message,
                timeout=duration,
                app_name="WiFiWatch"
            )
        except Exception as e:
            print(f"Notification error: {e}")