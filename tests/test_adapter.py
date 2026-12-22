import unittest

from health.app import create_rag_system
from health.domain import Clinic, Patient
from health.external.email_client import ExternalEmailClient
from health.external.sms_gateway import ExternalSmsGateway
from health.patterns.adapter import EmailNotificationAdapter, SmsNotificationAdapter

ALI = Patient("p1", "Ali", 30, email="ali@mail.com")
COMPLAINT = "Kalbim çok hızlı çarpıyor ve başım dönüyor"


class SmsAdapterTests(unittest.TestCase):
    def setUp(self):
        self.gateway = ExternalSmsGateway()
        self.adapter = SmsNotificationAdapter(self.gateway, {"ali@mail.com": "+905550000001"})

    def test_translates_recipient_to_phone_number(self):
        self.adapter.send("ali@mail.com", "Randevunuz onaylandı.")
        record = self.gateway.outbox[0]
        self.assertEqual((record.msisdn, record.body, record.sender), ("+905550000001", "Randevunuz onaylandı.", "SAGLIK"))

    def test_long_message_is_truncated_to_sms_limit(self):
        self.adapter.send("ali@mail.com", "x" * 300)
        self.assertEqual(len(self.gateway.outbox[0].body), 160)
        self.assertTrue(self.gateway.outbox[0].body.endswith("…"))

    def test_unknown_recipient_is_recorded_not_sent(self):
        self.adapter.send("bilinmeyen", "merhaba")
        self.assertEqual(self.gateway.outbox, [])
        self.assertEqual(self.adapter.undelivered, ["bilinmeyen"])


class EmailAdapterTests(unittest.TestCase):
    def setUp(self):
        self.client = ExternalEmailClient()
        self.adapter = EmailNotificationAdapter(self.client, {"dr_kalp": "dr_kalp@hastane.example"})

    def test_address_recipient_is_used_directly(self):
        self.adapter.send("ali@mail.com", "Merhaba")
        record = self.client.sent_items[0]
        self.assertEqual((record.to_addr, record.subject, record.html_body),
                         ("ali@mail.com", "Randevu bildirimi", "<p>Merhaba</p>"))

    def test_id_recipient_is_resolved_via_directory(self):
        self.adapter.send("dr_kalp", "Yeni randevu")
        self.assertEqual(self.client.sent_items[0].to_addr, "dr_kalp@hastane.example")

    def test_message_is_html_escaped(self):
        self.adapter.send("ali@mail.com", "<b>yanlış</b>")
        self.assertEqual(self.client.sent_items[0].html_body, "<p>&lt;b&gt;yanlış&lt;/b&gt;</p>")

    def test_unknown_recipient_is_recorded_not_sent(self):
        self.adapter.send("dr_yok", "merhaba")
        self.assertEqual(self.client.sent_items, [])
        self.assertEqual(self.adapter.undelivered, ["dr_yok"])


class AdapterWithSystemTests(unittest.TestCase):
    def test_facade_works_unchanged_with_sms_adapter(self):
        gateway = ExternalSmsGateway()
        adapter = SmsNotificationAdapter(gateway, {"ali@mail.com": "+905550000001", "dr_kalp": "+905550000002"})
        facade, _, _ = create_rag_system(notifier=adapter)
        facade.register_doctor("dr_kalp", Clinic.CARDIOLOGY)
        appt = facade.request_appointment(ALI, COMPLAINT)
        facade.confirm_appointment(appt.appointment_id)
        self.assertEqual({r.msisdn for r in gateway.outbox}, {"+905550000001", "+905550000002"})

    def test_adapters_are_interchangeable_for_the_system(self):
        sms_gateway, mail_client = ExternalSmsGateway(), ExternalEmailClient()
        cases = [
            (SmsNotificationAdapter(sms_gateway, {"ali@mail.com": "+905550000001"}), lambda: sms_gateway.outbox),
            (EmailNotificationAdapter(mail_client), lambda: mail_client.sent_items),
        ]
        for adapter, delivered in cases:
            with self.subTest(adapter=type(adapter).__name__):
                facade, _, _ = create_rag_system(notifier=adapter)
                facade.request_appointment(ALI, COMPLAINT)
                self.assertEqual(len(delivered()), 1)


if __name__ == "__main__":
    unittest.main()
