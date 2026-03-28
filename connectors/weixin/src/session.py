from dataclasses import dataclass


@dataclass(slots=True)
class SessionState:
    is_authenticated: bool = False
    health: str = "starting"
    last_error: str | None = None


class SessionStore:
    """Placeholder for connector-owned session persistence."""

    def __init__(self) -> None:
        self._state = SessionState()

    def load(self) -> SessionState:
        return SessionState(
            is_authenticated=self._state.is_authenticated,
            health=self._state.health,
            last_error=self._state.last_error,
        )

    def save(self, state: SessionState) -> None:
        self._state = SessionState(
            is_authenticated=state.is_authenticated,
            health=state.health,
            last_error=state.last_error,
        )
