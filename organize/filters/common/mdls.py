import plistlib
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def read_mdls_date(path: Path, attribute: str) -> datetime:
    # Raw mdls dates depend on the user's locale and clock settings.
    cmd = ["mdls", "-plist", "-", "-name", attribute, str(path)]
    metadata = plistlib.loads(subprocess.check_output(cmd))
    value = metadata.get(attribute)
    if isinstance(value, datetime):
        # plistlib returns naive UTC datetimes by default.
        return value.replace(tzinfo=UTC)
    raise ValueError(f"{attribute} not available")
