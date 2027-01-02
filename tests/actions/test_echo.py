from collections import Counter
from datetime import datetime

from conftest import make_files

from organize import Config


def test_echo_basic(testoutput):
    Config.from_string(
        """
        rules:
          - actions:
              - echo: "Hello World"
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["Hello World"]


def test_echo_args(testoutput):
    Config.from_string(
        """
        rules:
          - actions:
              - echo: "Date formatting: {now().strftime('%Y')}"
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == [f"Date formatting: {datetime.now().year}"]


def test_echo_path(fs, testoutput):
    make_files(["fileA.txt", "fileB.txt"], "test")
    Config.from_string(
        """
        rules:
          - locations: /test
            actions:
              - echo: "{path.stem}"
        """
    ).execute(simulate=False, output=testoutput)
    assert Counter(testoutput.messages) == Counter(["fileA", "fileB"])


def test_echo_blocks_mutating_path_methods(fs, testoutput):
    import jinja2
    import pytest

    make_files(["fileA.pdf"], "test")
    with pytest.raises(jinja2.exceptions.SecurityError):
        Config.from_string(
            """
            rules:
              - locations: /test
                actions:
                  - echo: "{path.unlink()}"
            """
        ).execute(simulate=True, output=testoutput)
    assert fs.exists("/test/fileA.pdf")


def test_echo_blocks_dunder_path_access(fs, testoutput):
    import jinja2
    import pytest

    make_files(["fileA.pdf"], "test")
    with pytest.raises(jinja2.exceptions.SecurityError):
        Config.from_string(
            """
            rules:
              - locations: /test
                actions:
                  - echo: "{path.__class__.unlink(path)}"
            """
        ).execute(simulate=True, output=testoutput)
    assert fs.exists("/test/fileA.pdf")
