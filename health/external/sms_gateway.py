"""Üçüncü taraf bir SMS sağlayıcısını taklit eder.

Arayüzü bizim INotificationService.send(recipient, message) arayüzümüzden FARKLIDIR:
numara, gövde ve gönderen adı ayrı parametrelerdir; sonuç olarak mesaj kimliği döner.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SmsRecord:
    msisdn: str
    body: str
    sender: str
    message_id: str


# Kalıp: Adapter | Rol: Adaptee
class ExternalSmsGateway:
    def __init__(self) -> None:
        self.outbox: list[SmsRecord] = []

    def submit_message(self, msisdn: str, body: str, sender: str = "SAGLIK") -> str:
        message_id = f"sms-{len(self.outbox) + 1}"
        self.outbox.append(SmsRecord(msisdn, body, sender, message_id))
        return message_id
