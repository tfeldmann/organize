from pathlib import Path

import pytest
from conftest import make_files

from organize import Config
from organize.filters.extension import Extension


@pytest.mark.parametrize(
    "path,match,suffix",
    (
        ("/somefile.pdf", True, "pdf"),
        ("/home/test/somefile.pdf.jpeg", False, "jpeg"),
        ("/home/test/gif.TXT", False, "TXT"),
        ("/home/test/txt.GIF", True, "GIF"),
    ),
)
def test_extension(path, match, suffix):
    extension = Extension(["JPG", ".gif", "pdf"])
    result_suffix, result_match = extension.suffix_match(Path(path))
    assert result_match == match
    assert result_suffix == suffix


def test_numeric_extensions():
    zero = Extension(0)
    assert zero.suffix_match(Path("part.0")) == ("0", True)
    assert not zero.suffix_match(Path("part.txt"))[1]
    assert Extension(123).suffix_match(Path("part.123"))[1]
    mixed = Extension([123, ".TXT"])
    assert mixed.suffix_match(Path("part.123"))[1]
    assert mixed.suffix_match(Path("part.txt"))[1]


def test_extension_empty_needs_a_suffix():
    assert not Extension().suffix_match(Path("LICENSE"))[1]


def test_extension_empty():
    suffix, match = Extension().suffix_match(Path("any.txt"))
    assert suffix == "txt"
    assert match


def test_filename_move(fs, testoutput):
    files = {
        "test.jpg": "",
        "asd.JPG": "",
        "nomatch.jpg.zip": "",
        "camel.jPeG": "",
    }
    make_files(files, "test")
    config = """
        rules:
        - locations: /test
          filters:
            - name
            - extension:
              - .jpg
              - jpeg
          actions:
            - echo: 'Found JPG file: {name}'
        """
    Config.from_string(config).execute(simulate=False, output=testoutput)
    assert testoutput.messages == [
        "Found JPG file: asd",
        "Found JPG file: camel",
        "Found JPG file: test",
    ]
