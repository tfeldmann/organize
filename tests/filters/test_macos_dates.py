import plistlib
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from organize.filters.date_added import read_date_added
from organize.filters.date_lastused import read_date_lastused


@pytest.mark.parametrize(
    ("reader", "attribute"),
    [
        (read_date_added, "kMDItemDateAdded"),
        (read_date_lastused, "kMDItemLastUsedDate"),
    ],
)
@pytest.mark.parametrize("available", [True, False])
def test_mdls_date(monkeypatch, reader, attribute, available):
    path = Path("file with spaces.pdf")
    date = datetime(2024, 1, 15, 21, 30)

    def mdls(cmd, **kwargs):
        if "-raw" in cmd:
            return "2024-01-15 下午9:30:00 +0000" if available else "(null)"
        assert cmd == ["mdls", "-plist", "-", "-name", attribute, str(path)]
        return plistlib.dumps({attribute: date} if available else {})

    monkeypatch.setattr(subprocess, "check_output", mdls)
    if available:
        result = reader(path)
        assert result == date.replace(tzinfo=UTC)
    else:
        with pytest.raises(ValueError):
            reader(path)
