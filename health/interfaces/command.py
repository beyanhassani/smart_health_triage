"""Command rolü: randevu üzerindeki bir işlemin nesne olarak soyutlaması."""
from __future__ import annotations

from abc import ABC, abstractmethod


# Kalıp: Command | Rol: Command
class AppointmentCommand(ABC):
    @property
    @abstractmethod
    def description(self) -> str:
        """İşlem geçmişinde gösterilecek kısa açıklama."""

    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...
