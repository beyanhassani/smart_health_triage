"""Command - Concrete Command'lar.

Her komut, bir randevu işlemini (onayla, iptal et, tamamla) nesne olarak taşır ve
işlemden önceki durumu hatırlayarak geri alınabilir. Receiver, randevu servisidir.
"""
from __future__ import annotations

from ...domain import AppointmentStatus
from ...interfaces import AppointmentCommand, IAppointmentService


# Kalıp: Command | Rol: ConcreteCommand (ortak taban)
class _StatusChangeCommand(AppointmentCommand):
    _target: AppointmentStatus
    _label: str

    def __init__(self, service: IAppointmentService, appointment_id: str, message: str = "") -> None:
        self._service = service
        self._appointment_id = appointment_id
        self._message = message
        self._previous: AppointmentStatus | None = None

    @property
    def description(self) -> str:
        return f"{self._label} (randevu {self._appointment_id})"

    def execute(self) -> None:
        previous = self._service.get(self._appointment_id).status
        self._service.change_status(self._appointment_id, self._target, self._message)
        self._previous = previous          # yalnızca işlem başarılıysa hatırlanır

    def undo(self) -> None:
        if self._previous is None:
            raise ValueError("komut henüz çalıştırılmadı")
        self._service.revert_status(self._appointment_id, self._previous, "İşlem geri alındı")


# Kalıp: Command | Rol: ConcreteCommand
class ConfirmAppointmentCommand(_StatusChangeCommand):
    _target = AppointmentStatus.CONFIRMED
    _label = "Onayla"


# Kalıp: Command | Rol: ConcreteCommand
class CancelAppointmentCommand(_StatusChangeCommand):
    _target = AppointmentStatus.CANCELLED
    _label = "İptal et"


# Kalıp: Command | Rol: ConcreteCommand
class CompleteAppointmentCommand(_StatusChangeCommand):
    _target = AppointmentStatus.COMPLETED
    _label = "Tamamla"
