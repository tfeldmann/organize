from pathlib import Path

import pytest
from conftest import make_files, read_files

from organize import Config


def test_standalone(testoutput):
    Config.from_string(
        """
        rules:
        - actions:
            - echo: "Do this"
            - echo: "And this"
        - actions:
            - echo: "And that"
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["Do this", "And this", "And that"]
    assert testoutput.msg_report.success_count == 2
    assert testoutput.msg_report.error_count == 0


def test_single_file(fs, testoutput):
    make_files(["foo.txt", "bar.txt"], "/test")
    Config.from_string(
        """
        rules:
          - locations:
              - /test/foo.txt
              - /test/bar.txt
            actions:
              - echo: '{path.name}'
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["foo.txt", "bar.txt"]


def test_multiple_pathes(fs, testoutput):
    make_files(["foo.txt", "bar.txt"], "/test")
    make_files(["foo.txt", "bar.txt"], "/test2")
    Config.from_string(
        """
        rules:
          - locations:
              - /test
              - /test2
            actions:
              - echo: '{path.name}'
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["bar.txt", "foo.txt"] * 2


def test_multiple_pathes_single_location(fs, testoutput):
    make_files(["foo.txt", "bar.txt"], "/test")
    make_files(["foo.txt", "bar.txt"], "/test2")
    Config.from_string(
        """
        rules:
          - locations:
              - path:
                - /test
                - /test2
            actions:
              - echo: '{path.name}'
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["bar.txt", "foo.txt", "bar.txt", "foo.txt"]


def test_multiple_dirs(fs, testoutput):
    make_files(["foo.txt", "bar.txt"], "/test")
    make_files(["foo.txt", "bar.txt"], "/test2")
    Config.from_string(
        """
        rules:
          - locations:
              - path:
                - /test
                - /test2
            targets: dirs
            actions:
              - echo: '{path.name}'
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == []


def test_at_sign_in_path(fs):
    # https://github.com/tfeldmann/organize/issues/332

    test_path = "/CloudStorage/ProtonDrive-xxxx@xxxx.xx/Documents.copy/"

    make_files(["foo.txt", "bar.txt"], "test")
    Config.from_string(
        f"""
        rules:
          - locations: test
            actions:
              - copy: '{test_path}'
        """
    ).execute(simulate=False)

    assert (Path(test_path) / "foo.txt").exists()
    assert (Path(test_path) / "bar.txt").exists()


@pytest.mark.parametrize(
    "location, expected",
    [
        ("path: test", ["top.txt", "nested.txt"]),
        ("{path: test, search: breadth}", ["top.txt", "nested.txt"]),
        ("{path: test, search: depth}", ["nested.txt", "top.txt"]),
    ],
)
def test_search(fs, testoutput, location, expected):
    make_files({"top.txt": "", "folder": {"nested.txt": ""}}, "test")
    Config.from_string(
        f"""
        rules:
          - locations:
              - {location}
            subfolders: true
            actions:
              - echo: '{{path.name}}'
        """
    ).execute(simulate=False, output=testoutput)
    assert testoutput.messages == expected


def test_search_depth_deletes_nested_empty_folders(fs):
    make_files({"a": {"b": {"c": {}}}, "keep": {"file.txt": "", "d": {}}}, "test")
    Config.from_string(
        """
        rules:
          - locations:
              - path: test
                search: depth
            targets: dirs
            subfolders: true
            filters:
              - empty
            actions:
              - delete
        """
    ).execute(simulate=False)
    assert read_files("test") == {"keep": {"file.txt": ""}}
