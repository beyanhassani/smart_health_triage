import unittest
from datetime import datetime

from health.app import create_default_system
from health.domain import AppointmentType, Clinic, Patient, TriageResult
from health.interfaces import ReportExporter
from health.patterns.composite import AppointmentGroup
from health.patterns.factory import creator_for
from health.patterns.template import CsvReportExporter, HtmlReportExporter, PlainTextReportExporter

CLOCK = lambda: datetime(2026, 12, 21, 10, 0)
ALI = Patient("p1", "Ali", 30)


def leaf(clinic=Clinic.CARDIOLOGY, patient=ALI):
    triage = TriageResult(40, clinic, AppointmentType.GENERAL)
    return creator_for(triage, CLOCK).book(patient, triage)


class RecordingExporter(ReportExporter):
    """Template method'un adımları hangi sırayla çağırdığını kaydeder."""

    def __init__(self):
        self.calls = []

    def header(self, count):
        self.calls.append(("header", count))
        return "H"

    def row(self, index, appointment):
        self.calls.append(("row", index))
        return f"R{index}"

    def footer(self, leaves):
        self.calls.append(("footer", len(leaves)))
        return "F"


class TemplateMethodTests(unittest.TestCase):
    def test_skeleton_order_is_fixed(self):
        exporter = RecordingExporter()
        result = exporter.export([leaf(), leaf(Clinic.DERMATOLOGY)])
        self.assertEqual(exporter.calls, [("header", 2), ("row", 1), ("row", 2), ("footer", 2)])
        self.assertEqual(result, "H\nR1\nR2\nF")

    def test_hook_default_footer_is_skipped(self):
        class NoFooter(RecordingExporter):
            footer = ReportExporter.footer
        self.assertEqual(NoFooter().export([leaf()]), "H\nR1")

    def test_abstract_steps_are_required(self):
        with self.assertRaises(TypeError):
            ReportExporter()

    def test_groups_are_flattened_to_leaf_rows(self):
        group = AppointmentGroup("g1", ALI, [leaf(), leaf(Clinic.ORTHOPEDICS)])
        exporter = RecordingExporter()
        exporter.export([leaf(Clinic.DERMATOLOGY), group])
        self.assertEqual([c for c in exporter.calls if c[0] == "row"], [("row", 1), ("row", 2), ("row", 3)])


class ConcreteExporterTests(unittest.TestCase):
    def setUp(self):
        self.appointments = [leaf(), leaf(Clinic.DERMATOLOGY)]

    def test_plain_text(self):
        out = PlainTextReportExporter().export(self.appointments)
        self.assertTrue(out.startswith("RANDEVU RAPORU (2 kayıt)"))
        self.assertIn("1. [general] Ali - cardiology", out)
        self.assertTrue(out.endswith("Toplam süre: 40 dk"))

    def test_csv_has_header_and_quotes_special_characters(self):
        tricky = Patient("p2", 'Ali, "Veli"', 30)
        out = CsvReportExporter().export([leaf(patient=tricky)])
        lines = out.split("\n")
        self.assertEqual(lines[0], "no,tur,hasta,klinik,zaman,durum,sure_dk")
        self.assertIn('"Ali, ""Veli"""', lines[1])
        self.assertEqual(len(lines), 2)                    # CSV'de alt bilgi (footer) yok

    def test_html_escapes_content_and_closes_table(self):
        evil = Patient("p3", "<b>Ali</b>", 30)
        out = HtmlReportExporter().export([leaf(patient=evil)])
        self.assertIn("&lt;b&gt;Ali&lt;/b&gt;", out)
        self.assertNotIn("<b>Ali</b>", out)
        self.assertTrue(out.endswith("</table>"))

    def test_same_data_three_formats_via_facade(self):
        facade, _ = create_default_system(CLOCK)
        facade.request_appointment(ALI, "kalp çarpıntısı var")
        facade.request_checkup(ALI, [Clinic.INTERNAL_MEDICINE, Clinic.DERMATOLOGY])
        for exporter in (PlainTextReportExporter(), CsvReportExporter(), HtmlReportExporter()):
            with self.subTest(exporter=type(exporter).__name__):
                out = facade.export_report(exporter)
                self.assertIn("dermatology", out)           # paket yapraklarına açılmış
                self.assertIn("cardiology", out)

    def test_empty_report_is_still_valid(self):
        facade, _ = create_default_system(CLOCK)
        self.assertIn("0 kayıt", facade.export_report(PlainTextReportExporter()))


if __name__ == "__main__":
    unittest.main()
