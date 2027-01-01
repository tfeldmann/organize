import pytest
from conftest import make_files, read_files

from organize import Config, ConfigError
from organize.filters import Size


def test_constrains_mope1():
    assert not Size("<1b,>2b").matches(1)
    assert Size(">=1b,<2b").matches(1)
    assert not Size(">1.000001b").matches(1)
    assert Size("<1.000001B").matches(1)
    assert Size("<1.000001").matches(1)
    assert Size("<=1,>=0.001kb").matches(1)
    assert Size("<1").matches(0)
    assert not Size(">1").matches(0)
    assert not Size("<1,>1b").matches(0)
    assert Size(">99.99999GB").matches(100000000000)
    assert Size("0").matches(0)


def test_fractional_unit_at_exact_byte_boundary():
    assert Size("1.001 kB").matches(1001)
    assert Size("<= 1.001 kB").matches(1001)
    assert not Size("> 1.001 kB").matches(1001)
    assert Size("0.125 KiB").matches(128)


def test_constrains_base():
    assert Size(">1kb,<1kib").matches(1010)
    assert Size(">1k,<1ki").matches(1010)
    assert Size("1k").matches(1000)
    assert Size("1000").matches(1000)


def test_other():
    assert Size("<100 Mb").matches(20)
    assert Size("<100 Mb, <10 mb, <1 mb, > 0").matches(20)
    assert Size(["<100 Mb", ">= 0 Tb"]).matches(20)


@pytest.mark.parametrize(
    "condition",
    ("> 10 megabytes", "10 kilobytes", "> 5 GB.", ">1.", "≥ 5 MB", "abc", "=> 5 MB"),
)
def test_invalid_condition(condition):
    with pytest.raises(ValueError, match="Invalid size format"):
        Size(condition)
    with pytest.raises(ValueError, match="Invalid size format"):
        Size(["> 1 kB", condition])


def test_empty_condition():
    assert Size("> 20k,").matches(20001)
    assert not Size("> 20k,").matches(20000)


def test_invalid_condition_in_config(fs):
    make_files({"small": "0", "big": "0" * 2000}, "test")
    config = """
        rules:
        - locations: "test"
          filters:
            - size: '> 10 megabytes'
          actions:
            - delete
        """
    with pytest.raises(ConfigError, match="Invalid size format"):
        Config.from_string(config).execute(simulate=False)
    assert read_files("test") == {"small": "0", "big": "0" * 2000}


def test_size_zero(fs):
    make_files(["1", "2", "3"], "test")
    config = """
        rules:
        - locations: "test"
          filters:
            - size: 0
          actions:
            - echo: '{path.name}'
            - delete
        """
    Config.from_string(config).execute(simulate=False)
    assert read_files("test") == {}


def test_basic(fs):
    files = {
        "empty": "",
        "full": "0" * 2000,
        "halffull": "0" * 1010,
        "two_thirds.txt": "0" * 666,
    }
    make_files(files, "test")
    config = """
        rules:
        - locations: "test"
          filters:
            - size: '> 1kb, <= 1.0 KiB'
          actions:
            - echo: '{path.name} {size.bytes}'
        - locations: "test"
          filters:
            - not size:
              - '> 0.5 kb'
              - '<1.0 KiB'
          actions:
            - delete
        """
    Config.from_string(config).execute(simulate=False)
    assert read_files("test") == {
        "halffull": "0" * 1010,
        "two_thirds.txt": "0" * 666,
    }


@pytest.mark.skip(reason="TODO - template vars in filters not supported")
def test_python_args(testfs):
    make_files(
        testfs,
        {
            "empty": "",
            "full": "0" * 2000,
            "halffull": "0" * 1010,
            "two_thirds.txt": "0" * 666,
        },
    )
    config = """
    rules:
    - folders: files
        filters:
        - python: |
            return 2000
        - filesize: '= {python}b'
        actions:
        - delete
    """
    Config.from_string(config).execute(simulate=False)
    assert read_files(testfs) == {
        "empty": "",
        "halffull": "0" * 1010,
        "two_thirds.txt": "0" * 666,
    }
