import asyncio
import os
import sys
from collections import deque
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import contextlib

from domain.models import Alarm


class AlarmService:
    def __init__(self, max_buffer: int = 200):
        self._buffer: deque = deque(maxlen=max_buffer)
        self._subscribers: list[asyncio.Queue] = []

    def push(self, alarm: Alarm) -> None:
        self._buffer.append(alarm)
        for q in self._subscribers[:]:
            with contextlib.suppress(asyncio.QueueFull):
                q.put_nowait(alarm)

    def get_recent(self, n: int = 50) -> list[Alarm]:
        return list(self._buffer)[-n:]

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self._subscribers:
            self._subscribers.remove(q)
