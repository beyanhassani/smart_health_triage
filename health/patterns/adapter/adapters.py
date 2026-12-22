"""Adapter - Adapter sınıfları (nesne adaptörü, kompozisyonla).

Target: INotificationService.send(recipient, message)
Adaptee'ler: ExternalSmsGateway ve ExternalEmailClient (farklı, değiştirilemeyen arayüzler).
Adapter'lar hem çağrıyı hem veriyi çevirir (alıcı -> numara/adres, mesaj -> SMS gövdesi/HTML).
"""
from __future__ import annotations

import html
from typing import Mapping

from ...external.email_client import ExternalEmailClient
from ...external.sms_gateway import ExternalSmsGateway
from ...interfaces import INotificationService

SMS_LIMIT = 160


# Kalıp: Adapter | Rol: Adapter
class SmsNotificationAdapter(INotificationService):
    def __init__(self, gateway: ExternalSmsGateway, directory: Mapping[str, str]) -> None:
        self._gateway = gateway
        self._directory = directory                 # alıcı kimliği -> telefon numarası
        self.undelivered: list[str] = []

    def send(self, recipient: str, message: str) -> None:
        number = self._directory.get(recipient)
        if number is None:
            self.undelivered.append(recipient)
            return
        body = message if len(message) <= SMS_LIMIT else message[:SMS_LIMIT - 1] + "…"
        self._gateway.submit_message(number, body)


# Kalıp: Adapter | Rol: Adapter
class EmailNotificationAdapter(INotificationService):
    def __init__(self, client: ExternalEmailClient, directory: Mapping[str, str] | None = None,
                 subject: str = "Randevu bildirimi") -> None:
        self._client = client
        self._directory = directory or {}           # alıcı kimliği -> e-posta adresi
        self._subject = subject
        self.undelivered: list[str] = []

    def send(self, recipient: str, message: str) -> None:
        address = recipient if "@" in recipient else self._directory.get(recipient)
        if address is None:
            self.undelivered.append(recipient)
            return
        self._client.deliver(address, self._subject, f"<p>{html.escape(message)}</p>")
