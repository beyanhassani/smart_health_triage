"""Template Method rolü: AbstractClass (rapor dışa aktarmanın değişmez iskeleti)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from .appointment import Appointment


# Kalıp: Template Method | Rol: AbstractClass
class ReportExporter(ABC):
    def export(self, appointments: Sequence[Appointment]) -> str:
        """Template method: adımların SIRASI sabittir; alt sınıflar yalnızca adımları doldurur."""
        leaves = [leaf for appointment in appointments for leaf in appointment.leaves()]
        parts = [self.header(len(leaves))]
        parts += [self.row(index, leaf) for index, leaf in enumerate(leaves, 1)]
        parts.append(self.footer(leaves))
        return self.join([part for part in parts if part])

    @abstractmethod
    def header(self, count: int) -> str:
        """Zorunlu adım: rapor başlığı."""

    @abstractmethod
    def row(self, index: int, appointment: Appointment) -> str:
        """Zorunlu adım: tek bir randevunun satırı."""

    def footer(self, leaves: Sequence[Appointment]) -> str:
        """Hook: varsayılan olarak alt bilgi yok; istenirse alt sınıf geçersiz kılar."""
        return ""

    def join(self, parts: Sequence[str]) -> str:
        """Hook: parçaların birleştirilme biçimi."""
        return "\n".join(parts)
