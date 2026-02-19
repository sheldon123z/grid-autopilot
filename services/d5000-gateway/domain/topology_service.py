import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from domain.models import TopologySnapshot


class TopologyService:
    def __init__(self):
        self._snapshot: TopologySnapshot = None

    def update(self, snapshot: TopologySnapshot):
        self._snapshot = snapshot

    def get_current_snapshot(self) -> TopologySnapshot:
        if self._snapshot is None:
            return TopologySnapshot(substations=[], lines=[], source_mode="mock")
        return self._snapshot
