import unittest

import main


def run_with(inputs):
    it = iter(inputs)
    lines = []

    def fake_input(prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError

    main.run(input_fn=fake_input, output=lines.append)
    return "\n".join(lines)


class CliTests(unittest.TestCase):
    def test_general_complaint_confirmed_notifies_patient_and_doctor(self):
        out = run_with(["Ali", "ali@mail.com", "1", "Kalbim çok hızlı çarpıyor ve başım dönüyor", "e", "q"])
        self.assertIn("Klinik: cardiology", out)
        self.assertIn("bildirim -> dr_kalp", out)
        self.assertIn("onaylandı", out)

    def test_critical_complaint_skips_rag(self):
        out = run_with(["Ali", "", "1", "Şiddetli göğüs ağrısı var", "h", "q"])
        self.assertIn("Tür: emergency", out)
        self.assertIn("yok (güvenlik ağı", out)
        self.assertIn("iptal edildi", out)

    def test_medical_record_rbac(self):
        out = run_with(["Ali", "", "2", "4", "2", "1", "q"])
        self.assertIn("yönetici: REDDEDİLDİ", out)
        self.assertIn("doktor: İZİN VERİLDİ", out)

    def test_strategy_switch_changes_result(self):
        fracture = "Kolum kırıldı şiddetli ağrı"
        out = run_with(["Ali", "", "1", fracture, "e", "3", "2", "1", fracture, "e", "q"])
        self.assertIn("Tür: general", out)
        self.assertIn("Politika değiştirildi: Conservative", out)
        self.assertIn("Tür: emergency", out)

    def test_empty_complaint_and_invalid_choices_do_not_crash(self):
        out = run_with(["Ali", "", "1", "   ", "9", "2", "7", "q"])
        self.assertIn("Hata:", out)
        self.assertGreaterEqual(out.count("Geçersiz seçim."), 2)

    def test_exits_cleanly_on_end_of_input(self):
        self.assertIn("Çıkılıyor.", run_with(["Ali"]))


if __name__ == "__main__":
    unittest.main()
