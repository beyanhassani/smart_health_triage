"""Etkileşimli konsol uygulaması.  Kullanım:  python main.py

Şikâyetinizi yazın; sistem triage yapar, randevu oluşturur ve bildirim gönderir.
Bildirim kanalı olarak ekran, SMS (sahte ağ geçidi) veya e-posta (sahte istemci) seçilebilir.
Çevrimdışı çalışır (yerel embedding + sahte LLM).
"""
from html import unescape

from health.app import create_rag_system
from health.domain import (AccessDeniedError, Clinic, Complaint, MedicalRecordData,
                           NothingToUndoError, Patient, Role, User)
from health.external.email_client import ExternalEmailClient
from health.external.sms_gateway import ExternalSmsGateway
from health.patterns.adapter import EmailNotificationAdapter, SmsNotificationAdapter
from health.patterns.template import (CsvReportExporter, HtmlReportExporter,
                                      PlainTextReportExporter)
from health.patterns.strategy import (ConservativeSeverityStrategy, TopMatchSeverityStrategy,
                                      WeightedAverageSeverityStrategy)
from health.services import InMemoryNotificationService

MENU = """
--- MENÜ ---
1) Yeni şikâyet gir
2) Tıbbi kaydı görüntüle (rol seç)
3) Skor politikasını değiştir
4) Son işlemi geri al
5) İşlem geçmişi
6) Check-up paketi oluştur
7) Randevu raporu al
q) Çıkış"""

DOCTORS = {Clinic.EMERGENCY: "dr_acil", Clinic.CARDIOLOGY: "dr_kalp", Clinic.NEUROLOGY: "dr_noroloji",
           Clinic.ORTHOPEDICS: "dr_ortopedi", Clinic.INTERNAL_MEDICINE: "dr_dahiliye",
           Clinic.DERMATOLOGY: "dr_cilt"}

CHECKUP_CLINICS = {"1": Clinic.CARDIOLOGY, "2": Clinic.INTERNAL_MEDICINE, "3": Clinic.ORTHOPEDICS,
                   "4": Clinic.DERMATOLOGY, "5": Clinic.NEUROLOGY}

EXPORTERS = {"1": ("metin", PlainTextReportExporter), "2": ("CSV", CsvReportExporter),
             "3": ("HTML", HtmlReportExporter)}

STRATEGIES = {"1": ("WeightedAverage", WeightedAverageSeverityStrategy),
              "2": ("Conservative", ConservativeSeverityStrategy),
              "3": ("TopMatch", TopMatchSeverityStrategy)}


def build_channel(choice: str, patient_key: str):
    """Seçilen bildirim kanalına göre (bildirim servisi, ekranda gösterilecek satırlar) döndürür."""
    doctor_ids = list(DOCTORS.values())
    if choice == "2":      # SMS: Adapter -> ExternalSmsGateway
        gateway = ExternalSmsGateway()
        directory = {patient_key: "+905550000001"}
        directory.update({d: f"+90555000001{i}" for i, d in enumerate(doctor_ids)})
        return (SmsNotificationAdapter(gateway, directory),
                lambda: [f"[SMS -> {r.msisdn}] {r.body}" for r in gateway.outbox])
    if choice == "3":      # E-posta: Adapter -> ExternalEmailClient
        client = ExternalEmailClient()
        directory = {patient_key: f"{patient_key}@hasta.example"}
        directory.update({d: f"{d}@hastane.example" for d in doctor_ids})
        return (EmailNotificationAdapter(client, directory),
                lambda: [f"[E-POSTA -> {r.to_addr}] ({r.subject}) {unescape(r.html_body)}"
                         for r in client.sent_items])
    notifier = InMemoryNotificationService()
    return (notifier,
            lambda: [f"[bildirim -> {n.recipient}] {n.message}" for n in notifier.sent])


def run(input_fn=input, output=print) -> None:
    try:
        name = input_fn("Adınız: ").strip() or "Ali"
        email = input_fn("E-posta (boş bırakabilirsiniz): ").strip()
        patient = Patient("p1", name, 30, email)
        output("   Bildirim kanalı: 1) ekran  2) SMS (sahte ağ geçidi)  3) e-posta (sahte istemci)")
        notifier, lines = build_channel(input_fn("Kanal seçin (boş = ekran): ").strip(),
                                        email or patient.patient_id)

        facade, _, engine = create_rag_system(notifier=notifier)
        for clinic, doctor_id in DOCTORS.items():
            facade.register_doctor(doctor_id, clinic)
        facade.add_medical_record(MedicalRecordData(patient.patient_id, ("astım",), ("ventolin",), "ilk muayene"))
        shown = 0

        def show_new() -> None:
            nonlocal shown
            current = lines()
            for line in current[shown:]:
                output("   " + line)
            shown = len(current)

        while True:
            output(MENU)
            choice = input_fn("Seçiminiz: ").strip().lower()

            if choice == "q":
                output("Çıkılıyor.")
                return

            if choice == "1":
                text = input_fn("Şikâyetinizi yazın: ")
                try:
                    triage = engine.assess(Complaint(patient.patient_id, text))
                except ValueError as exc:
                    output(f"   Hata: {exc}")
                    continue
                output(f"   Klinik: {triage.clinic.value} | Tür: {triage.appointment_type.value} "
                       f"| Skor: {triage.severity_score}")
                output(f"   Kaynak dokümanlar: {list(triage.sources) or 'yok (güvenlik ağı veya eşleşme yok)'}")
                appointment = facade.request_appointment(patient, text)
                output("   Randevu: " + appointment.describe())
                show_new()
                if input_fn("Randevu onaylansın mı? (e/h): ").strip().lower() == "e":
                    facade.confirm_appointment(appointment.appointment_id, "Lütfen zamanında geliniz")
                else:
                    facade.cancel_appointment(appointment.appointment_id, "Hasta vazgeçti")
                show_new()

            elif choice == "2":
                users = {"1": ("doktor", User("d1", Role.DOCTOR)),
                         "2": ("hasta (kendi kaydı)", User(patient.patient_id, Role.PATIENT)),
                         "3": ("başka hasta", User("p2", Role.PATIENT)),
                         "4": ("yönetici", User("a1", Role.ADMIN))}
                output("   Rol: 1) doktor  2) hasta (kendi kaydı)  3) başka hasta  4) yönetici")
                pick = users.get(input_fn("Rol seçin: ").strip())
                if pick is None:
                    output("   Geçersiz seçim.")
                    continue
                label, user = pick
                try:
                    data = facade.read_medical_record(user, patient.patient_id)
                    output(f"   {label}: İZİN VERİLDİ -> tanılar={data.diagnoses}")
                except AccessDeniedError as exc:
                    output(f"   {label}: REDDEDİLDİ -> {exc}")

            elif choice == "3":
                output("   Politika: 1) WeightedAverage  2) Conservative  3) TopMatch")
                pick = STRATEGIES.get(input_fn("Politika seçin: ").strip())
                if pick is None:
                    output("   Geçersiz seçim.")
                    continue
                engine.set_strategy(pick[1]())
                output(f"   Politika değiştirildi: {pick[0]}")

            elif choice == "4":
                try:
                    output(f"   Geri alındı: {facade.undo_last_operation()}")
                    show_new()
                except NothingToUndoError:
                    output("   Geri alınacak işlem yok.")

            elif choice == "5":
                history = facade.operation_history()
                if not history:
                    output("   Henüz işlem yok.")
                for i, item in enumerate(history, 1):
                    output(f"   {i}. {item}")

            elif choice == "6":
                output("   Klinikler: 1) kardiyoloji  2) dahiliye  3) ortopedi  4) dermatoloji  5) nöroloji")
                keys = [k.strip() for k in input_fn("Klinik numaraları (virgülle, örn. 1,2,3): ").split(",")
                        if k.strip()]
                if not keys or any(k not in CHECKUP_CLINICS for k in keys):
                    output("   Geçersiz seçim.")
                    continue
                group = facade.request_checkup(patient, [CHECKUP_CLINICS[k] for k in keys])
                for line in group.describe().split("\n"):
                    output("   " + line)
                show_new()
                if input_fn("Paket onaylansın mı? (e/h): ").strip().lower() == "e":
                    facade.confirm_appointment(group.appointment_id, "Paketiniz onaylandı")
                else:
                    facade.cancel_appointment(group.appointment_id, "Hasta vazgeçti")
                show_new()

            elif choice == "7":
                output("   Biçim: 1) metin  2) CSV  3) HTML")
                pick = EXPORTERS.get(input_fn("Biçim seçin: ").strip())
                if pick is None:
                    output("   Geçersiz seçim.")
                    continue
                for line in facade.export_report(pick[1]()).split("\n"):
                    output("   " + line)

            else:
                output("   Geçersiz seçim.")
    except (EOFError, KeyboardInterrupt):
        output("\nÇıkılıyor.")


if __name__ == "__main__":
    run()
