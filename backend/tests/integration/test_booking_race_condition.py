from datetime import date, datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from opdvertex.modules.patients import repository as patients_repository
from tests.conftest import create_doctor


def test_database_rejects_a_double_booking_even_when_the_precheck_is_skipped(db_session):
    """Proves the actual guarantee against double-booking a doctor's slot is
    the database's partial unique index (migration 0007), not just the
    app-level pre-check in scheduling/service.py's ensure_slot_available.
    That check-then-insert is not atomic - two concurrent requests can both
    pass it before either commits - so this bypasses it entirely and
    inserts directly at the repository layer, simulating exactly that race."""
    doctor = create_doctor(db_session)
    scheduled_at = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)

    patient_a = patients_repository.create_patient(
        db_session,
        full_name="Alice",
        date_of_birth=date(1990, 1, 1),
        contact_phone="+1-555-0100",
        contact_email=None,
    )
    patients_repository.create_booking(
        db_session,
        patient_id=patient_a.id,
        doctor_id=doctor.id,
        scheduled_at=scheduled_at,
        reason_for_visit="First",
    )

    patient_b = patients_repository.create_patient(
        db_session,
        full_name="Bob",
        date_of_birth=date(1985, 1, 1),
        contact_phone="+1-555-0200",
        contact_email=None,
    )
    with pytest.raises(IntegrityError):
        patients_repository.create_booking(
            db_session,
            patient_id=patient_b.id,
            doctor_id=doctor.id,
            scheduled_at=scheduled_at,
            reason_for_visit="Second",
        )


def test_database_allows_rebooking_a_cancelled_slot(db_session):
    """The unique index is partial (WHERE status != 'cancelled'), so a
    cancelled booking must never block rebooking that same doctor+slot."""
    doctor = create_doctor(db_session)
    scheduled_at = datetime(2026, 8, 3, 9, 0, tzinfo=timezone.utc)

    patient_a = patients_repository.create_patient(
        db_session,
        full_name="Alice",
        date_of_birth=date(1990, 1, 1),
        contact_phone="+1-555-0100",
        contact_email=None,
    )
    cancelled = patients_repository.create_booking(
        db_session,
        patient_id=patient_a.id,
        doctor_id=doctor.id,
        scheduled_at=scheduled_at,
        reason_for_visit="First",
    )
    cancelled.status = "cancelled"
    db_session.flush()

    patient_b = patients_repository.create_patient(
        db_session,
        full_name="Bob",
        date_of_birth=date(1985, 1, 1),
        contact_phone="+1-555-0200",
        contact_email=None,
    )
    # Does not raise - the cancelled row is excluded from the index.
    patients_repository.create_booking(
        db_session,
        patient_id=patient_b.id,
        doctor_id=doctor.id,
        scheduled_at=scheduled_at,
        reason_for_visit="Second",
    )
