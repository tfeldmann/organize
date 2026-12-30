import pytest
from conftest import make_files

from organize import Config


@pytest.mark.parametrize(
    "filter_mode, expected_msgs",
    (
        ("any", ["foo", "x"]),
        ("all", ["foo"]),
        ("none", ["baz"]),
    ),
)
def test_filter_mode(fs, testoutput, filter_mode, expected_msgs):
    make_files(["foo.txt", "baz.bar", "x.txt"], "test")
    config = f"""
    rules:
      - locations: /test
        filters:
          - name: foo
          - extension: txt
        filter_mode: {filter_mode}
        actions:
          - echo: "{{name}}"
    """
    Config.from_string(config).execute(simulate=False, output=testoutput)
    assert testoutput.messages == expected_msgs


@pytest.mark.parametrize(
    "filter_mode, expected_msgs",
    (
        ("any", ["baz", "foo", "x"]),
        ("all", ["x"]),
        ("none", []),
    ),
)
def test_filter_mode_not(fs, testoutput, filter_mode, expected_msgs):
    make_files(["foo.txt", "baz.bar", "x.txt"], "test")
    config = f"""
    rules:
      - locations: /test
        filters:
          - not name: foo
          - extension: txt
        filter_mode: {filter_mode}
        actions:
          - echo: "{{name}}"
    """
    Config.from_string(config).execute(simulate=False, output=testoutput)
    assert testoutput.messages == expected_msgs


@pytest.mark.parametrize("filter_mode", ["all", "any", "none"])
def test_filter_exception_counts_as_error(fs, testoutput, filter_mode):
    make_files(["first.txt", "second.txt"], "test")
    config = f"""
    rules:
      - locations: /test
        filter_mode: {filter_mode}
        filters:
          - python: return 1 / 0
        actions:
          - echo: "unreachable"
    """
    Config.from_string(config).execute(simulate=True, output=testoutput)
    assert testoutput.messages == ["division by zero"] * 2
    assert testoutput.msg_report.success_count == 0
    assert testoutput.msg_report.error_count == 2


def test_any_reports_errors_even_when_another_filter_matches(fs, testoutput):
    make_files(["first.txt"], "test")
    config = """
    rules:
      - locations: /test
        filter_mode: any
        filters:
          - extension: txt
          - python: return 1 / 0
        actions:
          - echo: "matched"
      - locations: /test
        filters:
          - extension: jpg
        actions:
          - echo: "not matched"
    """
    Config.from_string(config).execute(simulate=False, output=testoutput)
    assert testoutput.messages == ["division by zero", "matched"]
    assert testoutput.msg_report.success_count == 1
    assert testoutput.msg_report.error_count == 1
