"""Üçüncü taraf bir e-posta istemcisini taklit eder.

Arayüzü bizimkinden FARKLIDIR: adres, konu ve HTML gövde ayrı parametrelerdir.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EmailRecord:
    to_addr: str
    subject: str
    html_body: str


# Kalıp: Adapter | Rol: Adaptee
class ExternalEmailClient:
    def __init__(self) -> None:
        self.sent_items: list[EmailRecord] = []

    def deliver(self, to_addr: str, subject: str, html_body: str) -> None:
        self.sent_items.append(EmailRecord(to_addr, subject, html_body))
