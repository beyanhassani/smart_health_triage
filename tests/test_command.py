import unittest
from datetime import datetime

from health.app import create_default_system
from health.domain import (AppointmentStatus as S, AppointmentType, Clinic, InvalidStatusTransitionError,
                           NothingToUndoError, Patient, TriageResult)
from health.patterns.command import (CancelAppointmentCommand, CommandInvoker,
                                     CompleteAppointmentCommand, ConfirmAppointmentCommand)
from health.patterns.factory import creator_for
from health.patterns.observer import AppointmentSubject
from health.services import AppointmentService

CLOCK = lambda: datetime(2026, 12, 21, 10, 0)
ALI = Patient("p1", "Ali", 30, email="ali@mail.com")


def scheduled_service():
    """Facade olmadan: yalnızca Receiver + Command + Invoker."""
    service = AppointmentService(AppointmentSubject())
    triage = TriageResult(40, Clinic.CARDIOLOGY, AppointmentType.GENERAL)
    appointment = creator_for(triage, CLOCK).book(ALI, triage)
    service.schedule(appointment)
    return service, appointment


class CommandTests(unittest.TestCase):
    def test_execute_changes_status_and_undo_restores_it(self):
        service, appt = scheduled_service()
        cmd = ConfirmAppointmentCommand(service, appt.appointment_id)
        cmd.execute()
        self.assertEqual(appt.status, S.CONFIRMED)
        cmd.undo()
        self.assertEqual(appt.status, S.PENDING)

    def test_undo_before_execute_is_rejected(self):
        service, appt = scheduled_service()
        with self.assertRaises(ValueError):
            CancelAppointmentCommand(service, appt.appointment_id).undo()

    def test_failed_command_does_not_remember_state(self):
        service, appt = scheduled_service()
        invoker = CommandInvoker()
        invoker.execute(CancelAppointmentCommand(service, appt.appointment_id))
        with self.assertRaises(InvalidStatusTransitionError):
            invoker.execute(ConfirmAppointmentCommand(service, appt.appointment_id))
        self.assertEqual(len(invoker.history), 1)          # başarısız komut geçmişe girmez
        self.assertEqual(appt.status, S.CANCELLED)

    def test_invoker_undoes_in_reverse_order(self):
        service, appt = scheduled_service()
        invoker = CommandInvoker()
        invoker.execute(ConfirmAppointmentCommand(service, appt.appointment_id))
        invoker.execute(CompleteAppointmentCommand(service, appt.appointment_id))
        self.assertEqual(appt.status, S.COMPLETED)
        invoker.undo_last()
        self.assertEqual(appt.status, S.CONFIRMED)
        invoker.undo_last()
        self.assertEqual(appt.status, S.PENDING)
        with self.assertRaises(NothingToUndoError):
            invoker.undo_last()

    def test_history_descriptions(self):
        service, appt = scheduled_service()
        invoker = CommandInvoker()
        invoker.execute(ConfirmAppointmentCommand(service, appt.appointment_id))
        self.assertEqual(invoker.history, (f"Onayla (randevu {appt.appointment_id})",))


class FacadeCommandTests(unittest.TestCase):
    def setUp(self):
        self.facade, self.notifier = create_default_system(CLOCK)
        self.appt = self.facade.request_appointment(ALI, "kalp çarpıntısı var")

    def messages(self):
        return [n.message for n in self.notifier.sent]

    def test_undo_notifies_patient_with_note(self):
        self.facade.confirm_appointment(self.appt.appointment_id)
        self.facade.undo_last_operation()
        self.assertEqual(self.appt.status, S.PENDING)
        self.assertTrue(any("tekrar beklemeye alındı" in m and "İşlem geri alındı" in m for m in self.messages()))

    def test_facade_history_and_undo_return_description(self):
        self.facade.confirm_appointment(self.appt.appointment_id)
        self.assertEqual(len(self.facade.operation_history()), 1)
        self.assertIn("Onayla", self.facade.undo_last_operation())
        self.assertEqual(self.facade.operation_history(), ())

    def test_cancel_can_be_undone_back_to_confirmed(self):
        self.facade.confirm_appointment(self.appt.appointment_id)
        self.facade.cancel_appointment(self.appt.appointment_id, "mazeret")
        self.facade.undo_last_operation()
        self.assertEqual(self.appt.status, S.CONFIRMED)

    def test_nothing_to_undo(self):
        with self.assertRaises(NothingToUndoError):
            self.facade.undo_last_operation()


if __name__ == "__main__":
    unittest.main()
