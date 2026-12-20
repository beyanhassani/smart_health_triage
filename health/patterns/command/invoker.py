"""Command - Invoker: komutları çalıştırır, geçmişini tutar ve son işlemi geri alır."""
from __future__ import annotations

from ...domain import NothingToUndoError
from ...interfaces import AppointmentCommand


# Kalıp: Command | Rol: Invoker
class CommandInvoker:
    def __init__(self) -> None:
        self._history: list[AppointmentCommand] = []

    def execute(self, command: AppointmentCommand) -> None:
        command.execute()                  # hata verirse geçmişe eklenmez
        self._history.append(command)

    def undo_last(self) -> AppointmentCommand:
        if not self._history:
            raise NothingToUndoError("geri alınacak işlem yok")
        command = self._history[-1]
        command.undo()
        self._history.pop()
        return command

    @property
    def history(self) -> tuple[str, ...]:
        return tuple(c.description for c in self._history)
