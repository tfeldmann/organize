import json
import os
from pathlib import Path

import pytest
from conftest import make_files, read_files

from organize.actions.common.conflict import next_free_name, resolve_conflict
from organize.output import JSONL
from organize.resource import Resource
from organize.template import Template


@pytest.mark.parametrize(
    "template,wanted,result",
    (
        ("{name}-{counter}{extension}", "file.txt", "file-2.txt"),
        (r"{name}-{'%02d' % counter}{extension}", "file.txt", "file-03.txt"),
        ("{name}{counter}{extension}", "file.txt", "file4.txt"),
        ("{name}{counter}{extension}", "other.txt", "other.txt"),
        ("{name} {counter}{extension}", "folder/test.txt", "folder/test 2.txt"),
        ("{name} {counter}{extension}", "folder/other.txt", "folder/other.txt"),
    ),
)
def test_next_free_name(fs, template, wanted, result):
    fs.create_file("file.txt")
    fs.create_file("file1.txt")
    fs.create_file("file-01.txt")
    fs.create_file("file-02.txt")
    fs.create_file("file2.txt")
    fs.create_file("file3.txt")
    fs.create_file("folder/test.txt")

    tmp = Template.from_string(template)
    assert next_free_name(dst=Path(wanted), template=tmp) == Path(result)


def test_next_free_name_exception(fs):
    fs.create_file("file.txt")
    fs.create_file("file1.txt")
    tmp = Template.from_string("{name}{extension}")
    with pytest.raises(ValueError):
        assert next_free_name(dst=Path("file.txt"), template=tmp)


@pytest.mark.parametrize(
    "mode,result,files",
    (
        (
            "skip",
            (True, "test/file.txt"),
            {"file.txt": "file", "other.txt": "other"},
        ),
        (
            "overwrite",
            (False, "test/other.txt"),
            {"file.txt": "file"},
        ),
        # ("trash", None, {"file.txt": "file", "other.txt": "other"}),
        (
            "rename_new",
            (False, "test/other2.txt"),
            {"file.txt": "file", "other.txt": "other"},
        ),
        (
            "rename_existing",
            (False, "test/other.txt"),
            {"file.txt": "file", "other2.txt": "other"},
        ),
    ),
)
def test_resolve_overwrite_conflict(fs, mode, result, files):
    make_files(
        {
            "file.txt": "file",
            "other.txt": "other",
        },
        "test",
    )
    output = JSONL()
    skip_action, use_dst = resolve_conflict(
        dst=Path("test/other.txt"),
        res=Resource(path=Path("test/file.txt")),
        conflict_mode=mode,
        rename_template=Template.from_string("{name}{counter}{extension}"),
        simulate=False,
        output=output,
    )
    assert (skip_action, use_dst) == (result[0], Path(result[1]))
    assert files == read_files("test")


def test_conflicting_folders(fs):
    make_files({"src": {}, "dir1": {"sub1": {}, "sub2": {}}}, "test")
    result = resolve_conflict(
        dst=Path("/test/dir1/sub1"),
        res=Resource(path=Path("/test/src")),
        rename_template=Template.from_string("{name} {counter}{extension}"),
        conflict_mode="rename_new",
        simulate=False,
        output=JSONL(),
    )
    assert not result.skip_action
    assert result.use_dst == Path("/test/dir1/sub1 2")


def test_rename_existing_message_contains_new_filename(fs, capsys):
    make_files(
        {
            "file.txt": "file",
            "other.txt": "other",
        },
        "test",
    )

    resolve_conflict(
        dst=Path("test/other.txt"),
        res=Resource(path=Path("test/file.txt")),
        conflict_mode="rename_existing",
        rename_template=Template.from_string("{name}{counter}{extension}"),
        simulate=False,
        output=JSONL(),
    )

    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert events[-1]["msg"] == 'Renaming existing to: "other2.txt"'


def resolve_deduplicate(src: str, dst: str):
    return resolve_conflict(
        dst=Path(dst),
        res=Resource(path=Path(src)),
        conflict_mode="deduplicate",
        rename_template=Template.from_string("{name} {counter}{extension}"),
        simulate=False,
        output=JSONL(),
    )


def set_mtime(*paths: str, mtime: int = 1_000_000_000):
    for path in paths:
        os.utime(path, (mtime, mtime))


def test_deduplicate_skips_identical_files(fs):
    make_files({"file.txt": "aaaa", "other.txt": "aaaa"}, "test")

    result = resolve_deduplicate("test/file.txt", "test/other.txt")

    assert result.skip_action
    assert result.use_dst == Path("test/file.txt")


def test_deduplicate_compares_contents_if_size_and_mtime_match(fs):
    make_files({"file.txt": "aaaa", "other.txt": "bbbb"}, "test")
    set_mtime("test/file.txt", "test/other.txt")

    result = resolve_deduplicate("test/file.txt", "test/other.txt")

    assert not result.skip_action
    assert result.use_dst == Path("test/other 2.txt")


def test_deduplicate_compares_contents_again_if_destination_was_replaced(fs):
    make_files({"file.txt": "aaaa", "other.txt": "aaaa"}, "test")
    set_mtime("test/file.txt", "test/other.txt")
    assert resolve_deduplicate("test/file.txt", "test/other.txt").skip_action

    Path("test/other.txt").write_text("bbbb")
    set_mtime("test/other.txt")

    assert not resolve_deduplicate("test/file.txt", "test/other.txt").skip_action


def test_deduplicate_never_skips_folders(fs):
    make_files({"src": {"a.txt": "a"}, "dst": {"a.txt": "a"}}, "test")

    result = resolve_deduplicate("test/src", "test/dst")

    assert not result.skip_action
    assert result.use_dst == Path("test/dst 2")
