import os

import pytest
from conftest import read_files

from organize import Config


def test_shell(tmp_path, testoutput):
    (tmp_path / "test.txt").touch()
    Config.from_string(
        f"""
        rules:
          - locations: '{tmp_path}'
            actions:
              - shell: 'touch {{path}}.bak'
        """
    ).execute(simulate=False, output=testoutput)
    assert read_files(tmp_path) == {
        "test.txt": "",
        "test.txt.bak": "",
    }


@pytest.mark.skipif(os.name != "posix", reason="POSIX shell quoting")
@pytest.mark.parametrize(
    "cmd",
    (
        "echo {path.name}",
        'echo "{path.name}"',
        "echo '{path.name}'",
        'echo "$(echo "{path.name}")"',
    ),
)
def test_shell_does_not_run_file_names(tmp_path, monkeypatch, testoutput, cmd):
    name = "a $(touch pwned) `touch pwned`; touch pwned '\"$unset_var.txt"
    files = tmp_path / "files"
    files.mkdir()
    (files / name).touch()
    monkeypatch.chdir(tmp_path)
    Config(
        rules=[
            {
                "locations": str(files),
                "actions": [
                    {"shell": cmd},
                    {"write": {"outfile": "out", "text": "{shell.output}"}},
                ],
            }
        ]
    ).execute(simulate=False, output=testoutput)
    assert not (tmp_path / "pwned").exists()
    assert (tmp_path / "out").read_text().strip() == name


# TODO
# def test_shell_basic():
#     shell = Shell(
#         "echo 'Hello World'",
#         simulation_output="-sim-",
#         simulation_returncode=127,
#     )
#     result = shell.run(simulate=True)
#     assert "-sim-" in result["shell"]["output"]
#     assert 127 == result["shell"]["returncode"]

#     result = shell.run(simulate=False)
#     result = result["shell"]
#     assert "Hello World" in result["output"]  # windows escapes the string
#     assert result["returncode"] == 0


# def test_shell_template_simulation():
#     shell = Shell("echo '{msg}'", run_in_simulation=True)
#     result = shell.run(msg="Hello", simulate=True)
#     result = result["shell"]
#     assert "Hello" in result["output"]
#     assert result["returncode"] == 0
