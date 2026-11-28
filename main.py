"""Etkileşimli konsol uygulaması.  Kullanım:  python main.py

Şikâyetinizi yazın; sistem triage yapar, randevu oluşturur ve bildirim gönderir.
Çevrimdışı çalışır (yerel embedding + sahte LLM).
"""
from health.app import create_rag_system
from health.domain import (AccessDeniedError, Clinic, Complaint, MedicalRecordData, Patient, Role,
                           User)
from health.patterns.strategy import (ConservativeSeverityStrategy, TopMatchSeverityStrategy,
                                      WeightedAverageSeverityStrategy)

MENU = """
--- MENÜ ---
1) Yeni şikâyet gir
2) Tıbbi kaydı görüntüle (rol seç)
3) Skor politikasını değiştir
q) Çıkış"""

DOCTORS = {Clinic.EMERGENCY: "dr_acil", Clinic.CARDIOLOGY: "dr_kalp", Clinic.NEUROLOGY: "dr_noroloji",
           Clinic.ORTHOPEDICS: "dr_ortopedi", Clinic.INTERNAL_MEDICINE: "dr_dahiliye",
           Clinic.DERMATOLOGY: "dr_cilt"}

STRATEGIES = {"1": ("WeightedAverage", WeightedAverageSeverityStrategy),
              "2": ("Conservative", ConservativeSeverityStrategy),
              "3": ("TopMatch", TopMatchSeverityStrategy)}


def run(input_fn=input, output=print) -> None:
    facade, notifier, engine = create_rag_system()
    for clinic, doctor_id in DOCTORS.items():
        facade.register_doctor(doctor_id, clinic)

    try:
        name = input_fn("Adınız: ").strip() or "Ali"
        email = input_fn("E-posta (boş bırakabilirsiniz): ").strip()
        patient = Patient("p1", name, 30, email)
        facade.add_medical_record(MedicalRecordData(patient.patient_id, ("astım",), ("ventolin",), "ilk muayene"))
        shown = 0

        def show_new() -> None:
            nonlocal shown
            for n in notifier.sent[shown:]:
                output(f"   [bildirim -> {n.recipient}] {n.message}")
            shown = len(notifier.sent)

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

            else:
                output("   Geçersiz seçim.")
    except (EOFError, KeyboardInterrupt):
        output("\nÇıkılıyor.")


if __name__ == "__main__":
    run()
