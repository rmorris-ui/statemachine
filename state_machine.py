from enum import Enum, auto
from dataclasses import dataclass, field


class State(Enum):
    OFF = auto()
    INITIALIZATION = auto()
    PBIT = auto()          # Power-On Built-In Test
    STANDBY = auto()
    ACTIVE = auto()
    FAULT = auto()
    MAINTENANCE = auto()
    IBIT = auto()          # Initiated Built-In Test


POWERED_STATES = {
    State.INITIALIZATION,
    State.PBIT,
    State.STANDBY,
    State.ACTIVE,
    State.FAULT,
    State.MAINTENANCE,
    State.IBIT,
}


@dataclass
class Signals:
    lv1_power: float = 0.0
    lv2_power: float = 0.0
    in_flight: int = 0
    maintenance_command: int = 0
    critical_initialization_fault: int = 0
    critical_cbit_fault: int = 0
    critical_pbit_fault: int = 0
    pbit_complete: int = 0
    active_command: int = 0
    shutdown_command: int = 0
    critical_fault_recoverable: int = 0
    ibit_command: int = 0
    ibit_complete: int = 0
    critical_ibit_fault: int = 0


class StateMachine:
    def __init__(self):
        self.state = State.OFF
        self.signals = Signals()
        self.history: list[tuple[State, State]] = []  # (from, to)

    # ------------------------------------------------------------------
    # Guard helpers
    # ------------------------------------------------------------------

    def _powered(self) -> bool:
        return self.signals.lv1_power >= 18 or self.signals.lv2_power >= 18

    def _power_lost(self) -> bool:
        return self.signals.lv1_power <= 18 and self.signals.lv2_power <= 18

    # ------------------------------------------------------------------
    # Core transition logic
    # ------------------------------------------------------------------

    def step(self) -> tuple[State, State] | None:
        """
        Evaluate all transition guards and update state.
        Returns (old_state, new_state) if a transition occurred, else None.
        """
        s = self.signals
        current = self.state
        next_state = None

        if current == State.OFF:
            if self._powered():
                next_state = State.INITIALIZATION

        elif current in POWERED_STATES:
            # Superstate exit — power lost always wins
            if self._power_lost():
                next_state = State.OFF

            elif current == State.INITIALIZATION:
                if s.critical_initialization_fault or s.critical_cbit_fault:
                    next_state = State.FAULT
                elif s.maintenance_command:
                    next_state = State.MAINTENANCE
                elif s.in_flight:
                    next_state = State.STANDBY
                else:
                    next_state = State.PBIT

            elif current == State.PBIT:
                if s.critical_pbit_fault or s.critical_cbit_fault:
                    next_state = State.FAULT
                elif s.pbit_complete:
                    next_state = State.STANDBY

            elif current == State.STANDBY:
                if s.active_command and not s.shutdown_command and not s.critical_fault_recoverable:
                    next_state = State.ACTIVE
                elif s.maintenance_command:
                    next_state = State.MAINTENANCE
                elif s.ibit_command:
                    next_state = State.IBIT

            elif current == State.ACTIVE:
                if s.critical_cbit_fault:
                    next_state = State.FAULT
                elif (not s.active_command
                      or s.shutdown_command
                      or s.critical_fault_recoverable):
                    next_state = State.STANDBY

            elif current == State.IBIT:
                if s.critical_ibit_fault or s.critical_cbit_fault:
                    next_state = State.FAULT
                elif s.ibit_complete or not s.ibit_command:
                    next_state = State.STANDBY

            elif current == State.MAINTENANCE:
                # Exit condition not explicit in diagram — assumed maintenance_command == 0
                if not s.maintenance_command:
                    next_state = State.STANDBY

            # FAULT is a terminal state within POWERED — no exit defined

        if next_state is not None and next_state != current:
            self.state = next_state
            self.history.append((current, next_state))
            return (current, next_state)

        return None

    # ------------------------------------------------------------------
    # Signal management
    # ------------------------------------------------------------------

    def set_signal(self, name: str, raw_value: str) -> None:
        if not hasattr(self.signals, name):
            raise ValueError(f"Unknown signal: '{name}'")

        field_type = type(getattr(self.signals, name))
        try:
            value = field_type(raw_value)
        except (ValueError, TypeError):
            raise ValueError(f"Cannot convert '{raw_value}' to {field_type.__name__} for signal '{name}'")

        setattr(self.signals, name, value)

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def status(self) -> str:
        lines = [f"  State   : {self.state.name}"]
        lines.append("  Signals :")
        for fname, fval in self.signals.__dataclass_fields__.items():
            val = getattr(self.signals, fname)
            lines.append(f"    {fname:<35} = {val}")
        return "\n".join(lines)

    def signal_names(self) -> list[str]:
        return list(self.signals.__dataclass_fields__.keys())
