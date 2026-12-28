import pytest
from pyfakefs.helpers import set_uid

from organize import Config


@pytest.mark.parametrize("targets", ["files", "dirs"])
def test_executable(fs, testoutput, targets):
    # pyfakefs hides directories without the owner's execute bit from normal users
    set_uid(0)
    create = fs.create_file if targets == "files" else fs.create_dir
    for name, bits in [
        ("owner", 0o100),
        ("group", 0o010),
        ("other", 0o001),
        ("plain", 0),
    ]:
        entry = create(f"/test/{name}")
        entry.st_mode = (entry.st_mode & ~0o111) | bits

    config = f"""
    rules:
      - locations: /test
        targets: {targets}
        filters:
          - executable
        actions:
          - echo: "{{path.name}}"
    """
    Config.from_string(config).execute(output=testoutput)
    assert sorted(testoutput.messages) == ["group", "other", "owner"]
