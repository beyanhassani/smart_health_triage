"""Template Method - Concrete Class'lar: aynı iskelet, üç farklı çıktı biçimi."""
from __future__ import annotations

import csv
import html
import io
from typing import Sequence

from ...interfaces import Appointment, ReportExporter


def _when(appointment: Appointment) -> str:
    return f"{appointment.scheduled_at:%d.%m.%Y %H:%M}"


# Kalıp: Template Method | Rol: ConcreteClass
class PlainTextReportExporter(ReportExporter):
    def header(self, count: int) -> str:
        return f"RANDEVU RAPORU ({count} kayıt)\n" + "-" * 40

    def row(self, index: int, appointment: Appointment) -> str:
        return (f"{index}. [{appointment.appointment_type.value}] {appointment.patient.name} - "
                f"{appointment.clinic_name} - {_when(appointment)} - {appointment.status.value} - "
                f"{appointment.duration_minutes} dk")

    def footer(self, leaves: Sequence[Appointment]) -> str:
        return "-" * 40 + f"\nToplam süre: {sum(a.duration_minutes for a in leaves)} dk"


def _csv_line(values: Sequence[object]) -> str:
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="").writerow(values)
    return buffer.getvalue()


# Kalıp: Template Method | Rol: ConcreteClass
class CsvReportExporter(ReportExporter):
    def header(self, count: int) -> str:
        return _csv_line(["no", "tur", "hasta", "klinik", "zaman", "durum", "sure_dk"])

    def row(self, index: int, appointment: Appointment) -> str:
        return _csv_line([index, appointment.appointment_type.value, appointment.patient.name,
                          appointment.clinic_name, _when(appointment), appointment.status.value,
                          appointment.duration_minutes])


# Kalıp: Template Method | Rol: ConcreteClass
class HtmlReportExporter(ReportExporter):
    def header(self, count: int) -> str:
        return (f"<table>\n<caption>Randevu raporu ({count} kayıt)</caption>\n"
                "<tr><th>No</th><th>Tür</th><th>Hasta</th><th>Klinik</th><th>Zaman</th>"
                "<th>Durum</th><th>Süre (dk)</th></tr>")

    def row(self, index: int, appointment: Appointment) -> str:
        cells = [index, appointment.appointment_type.value, appointment.patient.name,
                 appointment.clinic_name, _when(appointment), appointment.status.value,
                 appointment.duration_minutes]
        return "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in cells) + "</tr>"

    def footer(self, leaves: Sequence[Appointment]) -> str:
        return "</table>"
