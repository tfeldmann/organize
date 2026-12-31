import os
import subprocess
import sys


def test_output_survives_limited_stdout_encoding(tmp_path):
    # redirecting on Windows encodes stdout with the ANSI code page (e.g. cp1252)
    (tmp_path / "file.txt").touch()
    config = """
    rules:
      - locations: .
        actions:
          - echo: "found {path.name}"
    """
    proc = subprocess.run(
        [sys.executable, "-m", "organize", "sim", "--stdin"],
        input=config.encode(),
        check=False,
        capture_output=True,
        cwd=tmp_path,
        env={
            **os.environ,
            "PYTHONIOENCODING": "cp1252",
        },
    )
    assert proc.returncode == 0, proc.stderr
    assert b"found file.txt" in proc.stdout
