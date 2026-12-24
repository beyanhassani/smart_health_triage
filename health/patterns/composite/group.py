"""Composite - Composite rolü: birden çok randevuyu tek randevu gibi yöneten paket.

Tek bir randevu (yaprak) ile paket (kompozit) aynı Appointment arayüzünü paylaşır; bu yüzden
mevcut Command, Observer ve servis kodu pakete HİÇ DEĞİŞMEDEN uygulanır. Paketler iç içe olabilir.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from ...domain import AppointmentStatus, AppointmentType, Patient
from ...interfaces import Appointment


# Kalıp: Composite | Rol: Composite
class AppointmentGroup(Appointment):
    def __init__(self, appointment_id: str, patient: Patient, children: Iterable[Appointment],
                 name: str = "check-up") -> None:
        children = list(children)
        if not children:
            raise ValueError("paket en az bir randevu içermelidir")
        self._children: list[Appointment] = []
        self._status = AppointmentStatus.PENDING
        super().__init__(appointment_id, patient, name, children[0].scheduled_at)
        for child in children:
            self.add(child)
        self.scheduled_at = min(c.scheduled_at for c in self._children)

    # --- çocuk yönetimi (yalnızca kompozitte; "güvenli" Composite) -------------
    @property
    def children(self) -> tuple[Appointment, ...]:
        return tuple(self._children)

    def add(self, child: Appointment) -> None:
        if child.patient.patient_id != self.patient.patient_id:
            raise ValueError("pakete başka bir hastanın randevusu eklenemez")
        self._children.append(child)
        child.status = self._status

    def remove(self, child: Appointment) -> None:
        if len(self._children) == 1 and child in self._children:
            raise ValueError("paketin son randevusu çıkarılamaz")
        self._children.remove(child)

    # --- durum: pakete verilen durum tüm çocuklara yayılır ---------------------
    @property
    def status(self) -> AppointmentStatus:
        return self._status

    @status.setter
    def status(self, value: AppointmentStatus) -> None:
        self._status = value
        for child in self._children:
            child.status = value

    # --- Component arayüzü: çocukların değerlerinden türetilir ------------------
    @property
    def appointment_type(self) -> AppointmentType:
        return min(self._children, key=lambda c: c.priority).appointment_type

    @property
    def priority(self) -> int:
        return min(c.priority for c in self._children)

    @property
    def duration_minutes(self) -> int:
        return sum(c.duration_minutes for c in self._children)

    def leaves(self) -> list[Appointment]:
        return [leaf for child in self._children for leaf in child.leaves()]

    def describe(self) -> str:
        head = (f"[PAKET] {self.patient.name} - {self.clinic_name} "
                f"({len(self.leaves())} randevu, {self.duration_minutes} dk) - "
                f"{self.scheduled_at:%d.%m.%Y %H:%M}")
        lines = [head]
        for child in self._children:
            lines += ["   " + line for line in child.describe().split("\n")]
        return "\n".join(lines)

    def schedule_sequentially(self, start: datetime | None = None) -> None:
        """Çocukları art arda planlar (biri bitince diğeri başlar)."""
        cursor = start or min(c.scheduled_at for c in self._children)
        for child in self._children:
            if isinstance(child, AppointmentGroup):
                child.schedule_sequentially(cursor)
            else:
                child.scheduled_at = cursor
            cursor += timedelta(minutes=child.duration_minutes)
        self.scheduled_at = min(c.scheduled_at for c in self._children)
