import unittest
from datetime import datetime, timedelta

from health.app import create_default_system
from health.domain import (AppointmentStatus as S, AppointmentType, Clinic, Patient, TriageResult)
from health.patterns.composite import AppointmentGroup
from health.patterns.factory import creator_for

CLOCK = lambda: datetime(2026, 12, 21, 10, 0)          # Pazartesi
ALI = Patient("p1", "Ali", 30, email="ali@mail.com")
VELI = Patient("p2", "Veli", 40)


def leaf(kind=AppointmentType.GENERAL, clinic=Clinic.CARDIOLOGY, patient=ALI):
    triage = TriageResult(40, clinic, kind)
    return creator_for(triage, CLOCK).book(patient, triage)


class CompositeTests(unittest.TestCase):
    def test_group_values_are_derived_from_children(self):
        g = AppointmentGroup("g1", ALI, [leaf(AppointmentType.GENERAL), leaf(AppointmentType.ONLINE),
                                         leaf(AppointmentType.EMERGENCY, Clinic.EMERGENCY)])
        self.assertEqual(g.duration_minutes, 20 + 15 + 45)       # toplam süre
        self.assertEqual(g.priority, 0)                          # en acil çocuk belirler
        self.assertEqual(g.appointment_type, AppointmentType.EMERGENCY)

    def test_leaf_and_group_share_the_same_interface(self):
        single, group = leaf(), AppointmentGroup("g1", ALI, [leaf(), leaf()])
        for a in (single, group):
            self.assertTrue(a.describe())
            self.assertIsInstance(a.duration_minutes, int)
            self.assertIsInstance(a.leaves(), list)

    def test_status_propagates_to_children_and_nested_groups(self):
        inner = AppointmentGroup("in", ALI, [leaf(), leaf()])
        outer = AppointmentGroup("out", ALI, [leaf(), inner])
        outer.status = S.CONFIRMED
        self.assertTrue(all(l.status is S.CONFIRMED for l in outer.leaves()))
        self.assertEqual(len(outer.leaves()), 3)

    def test_nested_duration_and_leaves(self):
        inner = AppointmentGroup("in", ALI, [leaf(), leaf()])
        outer = AppointmentGroup("out", ALI, [leaf(), inner])
        self.assertEqual(outer.duration_minutes, 60)
        self.assertEqual(inner.duration_minutes, 40)

    def test_sequential_scheduling_is_back_to_back(self):
        children = [leaf(), leaf(clinic=Clinic.DERMATOLOGY), leaf(clinic=Clinic.ORTHOPEDICS)]
        g = AppointmentGroup("g1", ALI, children)
        g.schedule_sequentially()
        start = children[0].scheduled_at
        self.assertEqual(children[1].scheduled_at - start, timedelta(minutes=children[0].duration_minutes))
        self.assertEqual(g.scheduled_at, start)

    def test_rejects_other_patients_and_empty_groups(self):
        with self.assertRaises(ValueError):
            AppointmentGroup("g1", ALI, [leaf(patient=VELI)])
        with self.assertRaises(ValueError):
            AppointmentGroup("g2", ALI, [])

    def test_cannot_remove_last_child(self):
        only = leaf()
        g = AppointmentGroup("g1", ALI, [only])
        with self.assertRaises(ValueError):
            g.remove(only)

    def test_add_syncs_new_child_with_group_status(self):
        g = AppointmentGroup("g1", ALI, [leaf()])
        g.status = S.CONFIRMED
        extra = leaf(clinic=Clinic.DERMATOLOGY)
        g.add(extra)
        self.assertEqual(extra.status, S.CONFIRMED)


class CheckupFlowTests(unittest.TestCase):
    def setUp(self):
        self.facade, self.notifier = create_default_system(CLOCK)
        self.group = self.facade.request_checkup(
            ALI, [Clinic.CARDIOLOGY, Clinic.INTERNAL_MEDICINE, Clinic.ORTHOPEDICS])

    def test_checkup_creates_one_group_with_all_clinics(self):
        self.assertEqual(len(self.group.leaves()), 3)
        self.assertEqual({l.clinic_name for l in self.group.leaves()},
                         {"cardiology", "internal_medicine", "orthopedics"})

    def test_existing_confirm_command_works_on_group_unchanged(self):
        self.facade.confirm_appointment(self.group.appointment_id)
        self.assertTrue(all(l.status is S.CONFIRMED for l in self.group.leaves()))

    def test_patient_gets_a_single_notification_for_the_whole_package(self):
        self.notifier._sent.clear()
        self.facade.confirm_appointment(self.group.appointment_id)
        self.assertEqual(len(self.notifier.sent), 1)

    def test_undo_restores_every_child(self):
        self.facade.confirm_appointment(self.group.appointment_id)
        self.facade.undo_last_operation()
        self.assertTrue(all(l.status is S.PENDING for l in self.group.leaves()))

    def test_requires_at_least_one_clinic(self):
        with self.assertRaises(ValueError):
            self.facade.request_checkup(ALI, [])


if __name__ == "__main__":
    unittest.main()
