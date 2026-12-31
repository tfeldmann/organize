"""
Copying a file can fail halfway, for example because the disk is full.
https://github.com/tfeldmann/organize/issues/342
"""

import errno
import os
import shutil
from pathlib import Path

import pytest
from conftest import make_files, read_files

from organize import Config

copy2 = shutil.copy2


def copy_until_disk_full(src, dst, *, follow_symlinks=True):
    content = Path(src).read_bytes()
    if content != b"large":
        return copy2(src, dst, follow_symlinks=follow_symlinks)
    Path(dst).write_bytes(content[:2])
    raise OSError(errno.ENOSPC, "No space left on device")


def copy_without_metadata(src, dst, *, follow_symlinks=True):
    shutil.copyfile(src, dst, follow_symlinks=follow_symlinks)
    raise OSError(errno.EINVAL, "Invalid argument")


def rename_across_devices(src, dst, **kwargs):
    raise OSError(errno.EXDEV, "Invalid cross-device link")


@pytest.fixture(autouse=True)
def two_devices(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "rename", rename_across_devices)


def run(action: str, targets: str = "files"):
    Config.from_string(
        f"""
        rules:
          - locations: src
            targets: {targets}
            actions:
              - {action}: dst/
        """
    ).execute(simulate=False)


@pytest.mark.parametrize("action", ["copy", "move"])
def test_removes_truncated_file(monkeypatch, action):
    monkeypatch.setattr(shutil, "copy2", copy_until_disk_full)
    make_files({"src": {"a.txt": "large"}, "dst": {"other.txt": "x"}})
    # the second run used to add another truncated file, "a 2.txt"
    run(action)
    run(action)
    assert read_files() == {"src": {"a.txt": "large"}, "dst": {"other.txt": "x"}}


@pytest.mark.parametrize("action", ["copy", "move"])
def test_removes_truncated_file_in_folder(monkeypatch, action):
    monkeypatch.setattr(shutil, "copy2", copy_until_disk_full)
    folder = {"a.txt": "large", "b.txt": "b"}
    make_files({"src": {"folder": folder}})
    run(action, targets="dirs")
    assert read_files() == {
        "src": {"folder": folder},
        "dst": {"folder": {"b.txt": "b"}},
    }


@pytest.mark.parametrize("action", ["copy", "move"])
def test_keeps_complete_file_without_metadata(monkeypatch, action):
    monkeypatch.setattr(shutil, "copy2", copy_without_metadata)
    make_files({"src": {"a.txt": "large"}})
    run(action)
    assert read_files() == {"src": {"a.txt": "large"}, "dst": {"a.txt": "large"}}
