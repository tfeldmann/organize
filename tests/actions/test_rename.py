import os

import pytest
from conftest import make_files, read_files

from organize import Config


def test_rename_issue51(fs):
    # test for issue https://github.com/tfeldmann/organize/issues/51
    files = {
        "19asd_WF_test2.PDF": "",
        "other.pdf": "",
        "18asd_WFX_test2.pdf": "",
    }
    make_files(files, "test")

    Config.from_string(
        """
        rules:
          - locations: "/test"
            filters:
            - extension
            - name:
                startswith: "19"
                contains:
                    - "_WF_"
            actions:
            - rename: "{name}_unread.{extension.lower()}"
            - copy:
                dest: "/test/copy/"
        """
    ).execute(simulate=False)
    assert read_files("test") == {
        "copy": {
            "19asd_WF_test2_unread.pdf": "",
        },
        "19asd_WF_test2_unread.pdf": "",
        "other.pdf": "",
        "18asd_WFX_test2.pdf": "",
    }


def test_rename_folders(fs):
    files = {
        "[DVD] Best Of Video 1080 [1080p]": {
            "[DVD] Best Of Video 1080 [1080p]": "",
            "Metadata": "",
        },
        "[DVD] This Is A Title [1080p]": {
            "[DVD] This Is A Title [1080p]": "",
            "Metadata": "",
        },
    }
    make_files(files, "test")
    Config.from_string(
        """
        rules:
          - name: "Renaming DVD folders"
            locations: "/test"
            targets: dirs
            filters:
            - name:
                contains: DVD
            actions:
            - rename:
                new_name: "{name.replace('[DVD] ','').replace(' [1080p]','').replace(' ', '_')}"
        """
    ).execute(simulate=False)
    assert read_files("test") == {
        "Best_Of_Video_1080": {
            "[DVD] Best Of Video 1080 [1080p]": "",
            "Metadata": "",
        },
        "This_Is_A_Title": {
            "[DVD] This Is A Title [1080p]": "",
            "Metadata": "",
        },
    }


def test_rename_in_subfolders(fs):
    files = {
        "folder": {
            "FIRST-RENAME.pdf": "",
            "Other": "",
        },
        "Another folder": {
            "Subfolder": {
                "RENAME-ME_TOO.txt": "",
            },
            "Metadata": "",
        },
    }
    make_files(files, "test")
    Config.from_string(
        """
        rules:
          - locations: "/test"
            subfolders: true
            filters:
            - name:
                contains: RENAME
            - extension
            actions:
            - rename: "DONE.{extension}"
        """
    ).execute(simulate=False)
    assert read_files("test") == {
        "folder": {
            "DONE.pdf": "",
            "Other": "",
        },
        "Another folder": {
            "Subfolder": {
                "DONE.txt": "",
            },
            "Metadata": "",
        },
    }


def test_filename_move(fs):
    make_files({"test.PY": ""}, "test")
    Config.from_string(
        """
        rules:
          - locations: "/test"
            filters:
            - extension
            actions:
            - rename: '{path.stem}{path.stem}.{extension.lower()}'
    """
    ).execute(simulate=False)
    assert read_files("test") == {"testtest.py": ""}


@pytest.mark.parametrize("simulate", (True, False))
@pytest.mark.parametrize(
    "mode",
    ("skip", "overwrite", "deduplicate", "trash", "rename_new", "rename_existing"),
)
@pytest.mark.parametrize(
    "action, option, dest",
    (("rename", "new_name", "foo.pdf"), ("move", "dest", "/test/foo.pdf")),
)
def test_change_case_on_case_insensitive_filesystem(
    fs, action, option, dest, mode, simulate
):
    fs.is_case_sensitive = False
    make_files({"Foo.PDF": "content"}, "/test")
    Config(
        rules=[
            {
                "locations": "/test",
                "actions": [{action: {option: dest, "on_conflict": mode}}],
            }
        ]
    ).execute(simulate=simulate)
    assert read_files("/test") == {"Foo.PDF" if simulate else "foo.pdf": "content"}


def test_copy_changing_case_keeps_source_on_case_insensitive_filesystem(fs):
    fs.is_case_sensitive = False
    make_files({"Foo.PDF": "content"}, "/test")
    Config.from_string(
        """
        rules:
          - locations: "/test"
            actions:
            - copy:
                dest: "/test/foo.pdf"
                on_conflict: overwrite
        """
    ).execute(simulate=False)
    assert read_files("/test") == {"Foo.PDF": "content"}


def test_rename_to_existing_hardlink_is_a_conflict(fs):
    make_files({"a.txt": "content"}, "/test")
    os.link("/test/a.txt", "/test/b.txt")
    Config.from_string(
        """
        rules:
          - locations: "/test"
            filters:
            - name: a
            actions:
            - rename: "b.txt"
        """
    ).execute(simulate=False)
    assert read_files("/test") == {"b.txt": "content", "b 2.txt": "content"}
