from datetime import UTC, datetime
from pathlib import Path

import pytest

from organize.filters import date_added, date_lastused


@pytest.mark.parametrize(
    "reader",
    [
        date_added.read_date_added,
        date_lastused.read_date_lastused,
    ],
)
@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("2024-01-15 09:30:00 +0000", datetime(2024, 1, 15, 9, 30, tzinfo=UTC)),
        ("2024-01-15 9:30:00 AM +0000", datetime(2024, 1, 15, 9, 30, tzinfo=UTC)),
        ("2024-01-15 9:30:00 PM +0000", datetime(2024, 1, 15, 21, 30, tzinfo=UTC)),
    ],
)
def test_mdls_date_parsing(monkeypatch, reader, output, expected):
    monkeypatch.setattr("subprocess.check_output", lambda *args, **kwargs: output)
    assert reader(Path("test.pdf")) == expected
