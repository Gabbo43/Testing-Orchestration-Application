import uuid
from datetime import datetime, timedelta

import pytest

from opdvertex.modules.patients.service import compute_fifo_position


def make_entries(count: int) -> list[tuple[uuid.UUID, datetime]]:
    base = datetime(2026, 1, 1, 9, 0, 0)
    ids = [uuid.uuid4() for _ in range(count)]
    return [(entry_id, base + timedelta(minutes=i)) for i, entry_id in enumerate(ids)]


def test_first_booking_is_position_one():
    entries = make_entries(1)
    assert compute_fifo_position(entries, entries[0][0]) == 1


def test_position_matches_booking_order():
    entries = make_entries(3)
    assert compute_fifo_position(entries, entries[0][0]) == 1
    assert compute_fifo_position(entries, entries[1][0]) == 2
    assert compute_fifo_position(entries, entries[2][0]) == 3


def test_out_of_order_input_is_still_sorted_by_booked_at():
    entries = make_entries(3)
    shuffled = [entries[2], entries[0], entries[1]]
    assert compute_fifo_position(shuffled, entries[0][0]) == 1
    assert compute_fifo_position(shuffled, entries[2][0]) == 3


def test_timestamp_tie_breaks_by_id():
    same_time = datetime(2026, 1, 1, 9, 0, 0)
    id_a, id_b = sorted([uuid.uuid4(), uuid.uuid4()])
    entries = [(id_b, same_time), (id_a, same_time)]
    assert compute_fifo_position(entries, id_a) == 1
    assert compute_fifo_position(entries, id_b) == 2


def test_missing_id_raises():
    entries = make_entries(2)
    with pytest.raises(ValueError):
        compute_fifo_position(entries, uuid.uuid4())
