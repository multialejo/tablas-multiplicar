"""Reloj inyectable: hora local del servidor (la zona horaria define el "día practicado")."""
from datetime import date, datetime


class Clock:
    def now(self) -> datetime:
        return datetime.now().replace(microsecond=0)

    def today(self) -> date:
        return self.now().date()


class FixedClock(Clock):
    def __init__(self, at: datetime):
        self.at = at

    def now(self) -> datetime:
        return self.at
