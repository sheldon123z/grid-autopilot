"""
Digital Twin Simulation Engine.

Provides time-stepping simulation with power flow calculation,
event injection, and real-time streaming capabilities.
"""

import asyncio
import copy
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Awaitable
from uuid import uuid4

try:
    from .network_builder import NetworkBuilder, NetworkState
    from .pandapower_solver import PandaPowerSolver, PowerFlowConfig, PowerFlowResult
except ImportError:  # pragma: no cover - fallback for direct module imports
    from services.network_builder import NetworkBuilder, NetworkState  # type: ignore
    from services.pandapower_solver import (  # type: ignore
        PandaPowerSolver,
        PowerFlowConfig,
        PowerFlowResult,
    )

logger = logging.getLogger(__name__)


class SimulationStatus(str, Enum):
    """Simulation execution status."""

    PENDING = "pending"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class SimulationEvent:
    """Event to be applied during simulation."""

    event_id: str
    timestamp_ms: int  # Simulation time in milliseconds
    event_type: str
    target_equipment: str
    parameters: dict[str, Any] = field(default_factory=dict)
    description: str = ""
    applied: bool = False


@dataclass
class SimulationFrame:
    """Single frame of simulation output."""

    frame_index: int
    timestamp_ms: int
    power_flow_result: PowerFlowResult | None = None
    applied_events: list[SimulationEvent] = field(default_factory=list)
    state_changes: dict[str, Any] = field(default_factory=dict)
    is_keyframe: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "frame_index": self.frame_index,
            "timestamp_ms": self.timestamp_ms,
            "power_flow_result": (
                self.power_flow_result.to_dict()
                if self.power_flow_result
                else None
            ),
            "applied_events": [
                {
                    "event_id": e.event_id,
                    "event_type": e.event_type,
                    "target_equipment": e.target_equipment,
                    "description": e.description,
                }
                for e in self.applied_events
            ],
            "state_changes": self.state_changes,
            "is_keyframe": self.is_keyframe,
        }


@dataclass
class SimulationConfig:
    """Configuration for simulation execution."""

    time_step_ms: int = 1000  # Time step in milliseconds
    keyframe_interval: int = 10  # Keyframe every N frames
    max_frames: int = 3600  # Maximum number of frames
    power_flow_config: PowerFlowConfig = field(default_factory=PowerFlowConfig)
    enable_power_flow: bool = True
    real_time_factor: float = 1.0  # Speed multiplier (1.0 = real time)


@dataclass
class SimulationResult:
    """Complete simulation result."""

    simulation_id: str
    status: SimulationStatus
    start_time: datetime
    end_time: datetime | None = None
    total_frames: int = 0
    duration_ms: int = 0
    error_message: str | None = None
    summary: dict[str, Any] = field(default_factory=dict)


class EventQueue:
    """Priority queue for simulation events ordered by timestamp."""

    def __init__(self):
        self._events: list[SimulationEvent] = []

    def add_event(self, event: SimulationEvent) -> None:
        """Add event to queue, maintaining timestamp order."""
        self._events.append(event)
        self._events.sort(key=lambda e: e.timestamp_ms)

    def add_events(self, events: list[SimulationEvent]) -> None:
        """Add multiple events to queue."""
        for event in events:
            self._events.append(event)
        self._events.sort(key=lambda e: e.timestamp_ms)

    def pop_events(self, current_time_ms: int) -> list[SimulationEvent]:
        """Pop all events that should be applied at or before current time."""
        to_apply = []
        while self._events and self._events[0].timestamp_ms <= current_time_ms:
            event = self._events.pop(0)
            if not event.applied:
                event.applied = True
                to_apply.append(event)
        return to_apply

    def peek_next(self) -> SimulationEvent | None:
        """Peek at the next event without removing it."""
        return self._events[0] if self._events else None

    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return len(self._events) == 0

    def clear(self) -> None:
        """Clear all events."""
        self._events.clear()


class SimulationEngine:
    """
    Digital Twin Simulation Engine.

    Executes time-stepping simulation with power flow calculation,
    event injection, and real-time streaming support.
    """

    def __init__(
        self,
        solver: PandaPowerSolver | None = None,
        builder: NetworkBuilder | None = None,
        config: SimulationConfig | None = None,
    ):
        """
        Initialize the simulation engine.

        Args:
            solver: Power flow solver instance
            builder: Network builder instance
            config: Simulation configuration
        """
        use_mock = not PandaPowerSolver.is_available()
        self.solver = solver or PandaPowerSolver(use_mock=use_mock)
        self.builder = builder or NetworkBuilder(use_mock=use_mock)
        self.config = config or SimulationConfig()

        # Simulation state
        self._simulation_id: str | None = None
        self._status = SimulationStatus.PENDING
        self._network: Any = None
        self._network_state: NetworkState | None = None
        self._event_queue = EventQueue()
        self._current_time_ms = 0
        self._frame_index = 0
        self._frames: deque[SimulationFrame] = deque(maxlen=1000)
        self._start_time: datetime | None = None
        self._pause_event: asyncio.Event | None = None
        self._stop_flag = False
        self._playback_speed = 1.0

        # Callbacks
        self._frame_callback: Callable[[SimulationFrame], Awaitable[None]] | None = None
        self._status_callback: Callable[[SimulationStatus], Awaitable[None]] | None = None

    @property
    def simulation_id(self) -> str | None:
        """Get current simulation ID."""
        return self._simulation_id

    @property
    def status(self) -> SimulationStatus:
        """Get current simulation status."""
        return self._status

    @property
    def current_time_ms(self) -> int:
        """Get current simulation time in milliseconds."""
        return self._current_time_ms

    @property
    def frame_count(self) -> int:
        """Get current frame count."""
        return self._frame_index

    async def initialize(
        self,
        network_state: NetworkState,
        events: list[SimulationEvent] | None = None,
        duration_ms: int = 300000,  # 5 minutes default
    ) -> str:
        """
        Initialize a new simulation.

        Args:
            network_state: Initial network state
            events: List of scheduled events
            duration_ms: Total simulation duration in milliseconds

        Returns:
            Simulation ID
        """
        self._simulation_id = f"sim_{uuid4().hex[:12]}"
        self._status = SimulationStatus.INITIALIZING
        self._network_state = network_state
        self._current_time_ms = 0
        self._frame_index = 0
        self._frames.clear()
        self._stop_flag = False
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Start unpaused

        # Build network
        logger.info(f"Building network for simulation {self._simulation_id}")
        self._network = self.builder.build(network_state)

        # Initialize event queue
        self._event_queue.clear()
        if events:
            self._event_queue.add_events(events)
            logger.info(f"Loaded {len(events)} events into queue")

        # Calculate initial power flow
        if self.config.enable_power_flow:
            logger.info("Calculating initial power flow")
            initial_pf = self.solver.calculate(self._network, self.config.power_flow_config)

            # Create initial keyframe
            initial_frame = SimulationFrame(
                frame_index=0,
                timestamp_ms=0,
                power_flow_result=initial_pf,
                is_keyframe=True,
            )
            self._frames.append(initial_frame)

            if self._frame_callback:
                await self._frame_callback(initial_frame)

        self._status = SimulationStatus.PENDING
        await self._notify_status()

        logger.info(f"Simulation {self._simulation_id} initialized")
        return self._simulation_id

    async def start(self) -> None:
        """Start simulation execution."""
        if self._status not in [SimulationStatus.PENDING, SimulationStatus.PAUSED]:
            logger.warning(f"Cannot start simulation in status {self._status}")
            return

        self._status = SimulationStatus.RUNNING
        self._start_time = datetime.now()
        await self._notify_status()

        logger.info(f"Starting simulation {self._simulation_id}")

        try:
            await self._run_simulation_loop()
        except asyncio.CancelledError:
            logger.info(f"Simulation {self._simulation_id} cancelled")
            self._status = SimulationStatus.CANCELLED
        except Exception as e:
            logger.error(f"Simulation {self._simulation_id} failed: {e}")
            self._status = SimulationStatus.FAILED

        await self._notify_status()

    async def _run_simulation_loop(self) -> None:
        """Main simulation loop."""
        max_time_ms = self.config.max_frames * self.config.time_step_ms

        while not self._stop_flag and self._current_time_ms < max_time_ms:
            # Check for pause
            await self._pause_event.wait()

            if self._stop_flag:
                break

            # Advance time
            self._current_time_ms += self.config.time_step_ms
            self._frame_index += 1

            # Get events for this time step
            events_to_apply = self._event_queue.pop_events(self._current_time_ms)

            # Apply events
            for event in events_to_apply:
                logger.info(
                    f"Applying event {event.event_id}: {event.event_type} "
                    f"on {event.target_equipment}"
                )
                self.builder.apply_event(
                    self._network,
                    {
                        "event_type": event.event_type,
                        "target_equipment": event.target_equipment,
                        "parameters": event.parameters,
                    },
                )

            # Calculate power flow
            pf_result = None
            if self.config.enable_power_flow:
                pf_result = self.solver.calculate(
                    self._network, self.config.power_flow_config
                )

            # Determine if keyframe
            is_keyframe = (self._frame_index % self.config.keyframe_interval) == 0

            # Create frame
            frame = SimulationFrame(
                frame_index=self._frame_index,
                timestamp_ms=self._current_time_ms,
                power_flow_result=pf_result,
                applied_events=events_to_apply,
                is_keyframe=is_keyframe,
            )

            # Store frame
            self._frames.append(frame)

            # Notify callback
            if self._frame_callback:
                await self._frame_callback(frame)

            # Real-time pacing
            if self._playback_speed > 0:
                sleep_time = (
                    self.config.time_step_ms / 1000.0 / self._playback_speed
                )
                await asyncio.sleep(sleep_time)

        # Mark completed if we finished normally
        if not self._stop_flag:
            self._status = SimulationStatus.COMPLETED
            logger.info(
                f"Simulation {self._simulation_id} completed: "
                f"{self._frame_index} frames, {self._current_time_ms}ms"
            )

    async def pause(self) -> None:
        """Pause simulation execution."""
        if self._status == SimulationStatus.RUNNING:
            self._status = SimulationStatus.PAUSED
            if self._pause_event:
                self._pause_event.clear()
            await self._notify_status()
            logger.info(f"Simulation {self._simulation_id} paused")

    async def resume(self) -> None:
        """Resume paused simulation."""
        if self._status == SimulationStatus.PAUSED:
            self._status = SimulationStatus.RUNNING
            if self._pause_event:
                self._pause_event.set()
            await self._notify_status()
            logger.info(f"Simulation {self._simulation_id} resumed")

    async def stop(self) -> None:
        """Stop simulation execution."""
        self._stop_flag = True
        if self._pause_event:
            self._pause_event.set()  # Unblock if paused
        self._status = SimulationStatus.CANCELLED
        await self._notify_status()
        logger.info(f"Simulation {self._simulation_id} stopped")

    async def seek(self, target_time_ms: int) -> SimulationFrame | None:
        """
        Seek to a specific simulation time.

        Note: This re-runs the simulation from start to the target time.

        Args:
            target_time_ms: Target time in milliseconds

        Returns:
            Frame at target time, or None if not possible
        """
        # Find nearest keyframe before target
        for frame in reversed(self._frames):
            if frame.timestamp_ms <= target_time_ms and frame.is_keyframe:
                # Would need to re-simulate from this point
                # For now, just return the closest frame
                pass

        # Return closest frame we have
        for frame in self._frames:
            if frame.timestamp_ms >= target_time_ms:
                return frame

        return None

    def set_playback_speed(self, speed: float) -> None:
        """
        Set playback speed multiplier.

        Args:
            speed: Speed multiplier (1.0 = real time, 2.0 = 2x speed)
        """
        self._playback_speed = max(0.1, min(10.0, speed))
        logger.info(f"Playback speed set to {self._playback_speed}x")

    async def inject_event(self, event: SimulationEvent) -> bool:
        """
        Inject an event during running simulation.

        Args:
            event: Event to inject

        Returns:
            True if event was queued successfully
        """
        if self._status not in [SimulationStatus.RUNNING, SimulationStatus.PAUSED]:
            logger.warning("Cannot inject event when simulation is not active")
            return False

        # Set event time to current time if not specified
        if event.timestamp_ms <= self._current_time_ms:
            event.timestamp_ms = self._current_time_ms + self.config.time_step_ms

        self._event_queue.add_event(event)
        logger.info(f"Injected event {event.event_id} at {event.timestamp_ms}ms")
        return True

    def get_frame(self, frame_index: int) -> SimulationFrame | None:
        """Get a specific frame by index."""
        for frame in self._frames:
            if frame.frame_index == frame_index:
                return frame
        return None

    def get_frames(
        self, start_index: int = 0, limit: int = 100
    ) -> list[SimulationFrame]:
        """Get a range of frames."""
        frames = [f for f in self._frames if f.frame_index >= start_index]
        return frames[:limit]

    def get_latest_frame(self) -> SimulationFrame | None:
        """Get the most recent frame."""
        return self._frames[-1] if self._frames else None

    def set_frame_callback(
        self, callback: Callable[[SimulationFrame], Awaitable[None]]
    ) -> None:
        """Set callback for frame updates."""
        self._frame_callback = callback

    def set_status_callback(
        self, callback: Callable[[SimulationStatus], Awaitable[None]]
    ) -> None:
        """Set callback for status changes."""
        self._status_callback = callback

    async def _notify_status(self) -> None:
        """Notify status callback."""
        if self._status_callback:
            await self._status_callback(self._status)

    def get_result(self) -> SimulationResult:
        """Get simulation result summary."""
        return SimulationResult(
            simulation_id=self._simulation_id or "",
            status=self._status,
            start_time=self._start_time or datetime.now(),
            end_time=datetime.now() if self._status in [
                SimulationStatus.COMPLETED,
                SimulationStatus.FAILED,
                SimulationStatus.CANCELLED,
            ] else None,
            total_frames=self._frame_index,
            duration_ms=self._current_time_ms,
            summary={
                "power_flow_calculations": self.solver.calculation_count,
                "events_processed": sum(
                    len(f.applied_events) for f in self._frames
                ),
            },
        )

    async def run_quick_simulation(
        self,
        network_state: NetworkState,
        events: list[SimulationEvent] | None = None,
        duration_ms: int = 60000,
        time_step_ms: int = 1000,
    ) -> SimulationResult:
        """
        Run a quick simulation without real-time pacing.

        Args:
            network_state: Initial network state
            events: List of events
            duration_ms: Duration in milliseconds
            time_step_ms: Time step in milliseconds

        Returns:
            SimulationResult
        """
        # Configure for fast execution
        self.config.time_step_ms = time_step_ms
        self._playback_speed = float("inf")  # No pacing

        # Initialize
        await self.initialize(network_state, events, duration_ms)

        # Run
        self._status = SimulationStatus.RUNNING
        self._start_time = datetime.now()

        max_frames = duration_ms // time_step_ms

        while self._frame_index < max_frames:
            self._current_time_ms += time_step_ms
            self._frame_index += 1

            # Apply events
            events_to_apply = self._event_queue.pop_events(self._current_time_ms)
            for event in events_to_apply:
                self.builder.apply_event(
                    self._network,
                    {
                        "event_type": event.event_type,
                        "target_equipment": event.target_equipment,
                        "parameters": event.parameters,
                    },
                )

            # Calculate power flow
            pf_result = None
            if self.config.enable_power_flow:
                pf_result = self.solver.calculate(
                    self._network, self.config.power_flow_config
                )

            # Create frame
            frame = SimulationFrame(
                frame_index=self._frame_index,
                timestamp_ms=self._current_time_ms,
                power_flow_result=pf_result,
                applied_events=events_to_apply,
                is_keyframe=(self._frame_index % self.config.keyframe_interval) == 0,
            )
            self._frames.append(frame)

        self._status = SimulationStatus.COMPLETED
        return self.get_result()

    @staticmethod
    def create_fault_event(
        target_equipment: str,
        timestamp_ms: int = 0,
        fault_type: str = "three_phase",
    ) -> SimulationEvent:
        """
        Create a fault event.

        Args:
            target_equipment: Equipment ID to fault
            timestamp_ms: When to apply the fault
            fault_type: Type of fault

        Returns:
            SimulationEvent
        """
        return SimulationEvent(
            event_id=f"fault_{uuid4().hex[:8]}",
            timestamp_ms=timestamp_ms,
            event_type="fault",
            target_equipment=target_equipment,
            parameters={"fault_type": fault_type},
            description=f"Fault on {target_equipment}",
        )

    @staticmethod
    def create_load_change_event(
        target_equipment: str,
        p_mw: float,
        q_mvar: float,
        timestamp_ms: int = 0,
    ) -> SimulationEvent:
        """
        Create a load change event.

        Args:
            target_equipment: Load ID
            p_mw: New active power
            q_mvar: New reactive power
            timestamp_ms: When to apply

        Returns:
            SimulationEvent
        """
        return SimulationEvent(
            event_id=f"load_change_{uuid4().hex[:8]}",
            timestamp_ms=timestamp_ms,
            event_type="load_change",
            target_equipment=target_equipment,
            parameters={"p_mw": p_mw, "q_mvar": q_mvar},
            description=f"Load change on {target_equipment}: P={p_mw}MW, Q={q_mvar}MVAR",
        )

    @staticmethod
    def create_line_trip_event(
        target_equipment: str,
        timestamp_ms: int = 0,
    ) -> SimulationEvent:
        """
        Create a line trip event.

        Args:
            target_equipment: Line ID
            timestamp_ms: When to apply

        Returns:
            SimulationEvent
        """
        return SimulationEvent(
            event_id=f"line_trip_{uuid4().hex[:8]}",
            timestamp_ms=timestamp_ms,
            event_type="line_trip",
            target_equipment=target_equipment,
            description=f"Line trip on {target_equipment}",
        )
