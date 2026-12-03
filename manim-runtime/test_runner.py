"""Golden tests for the figure sandbox and helpers (spec 18.1).

Run:  pytest manim-runtime/test_runner.py            (validation only, fast)
      SHALAV_RENDER_TESTS=1 pytest manim-runtime/...  (also renders ok/ in both themes)
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import shalav_runner as runner  # noqa: E402

OK = sorted((HERE / "golden" / "ok").glob("*.py"))
REJECT = sorted((HERE / "golden" / "reject").glob("*.py"))


@pytest.mark.parametrize("path", OK, ids=lambda p: p.stem)
def test_ok_scenes_validate(path):
    runner.compile_figure(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", REJECT, ids=lambda p: p.stem)
def test_reject_scenes_fail_validation(path):
    with pytest.raises(runner.ValidationError):
        runner.compile_figure(path.read_text(encoding="utf-8"))


def test_guard_refuses_modules_and_blocked_attrs():
    import manim
    import numpy

    with pytest.raises(AttributeError):
        runner._guard_get(manim, "utils")  # a module outside the allowlist
    with pytest.raises(AttributeError):
        runner._guard_get(numpy, "save")
    assert runner._guard_get(numpy, "linspace") is numpy.linspace
    assert runner._guard_get(numpy, "linalg") is numpy.linalg


@pytest.mark.skipif(not os.environ.get("SHALAV_RENDER_TESTS"), reason="set SHALAV_RENDER_TESTS=1")
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("path", OK, ids=lambda p: p.stem)
def test_ok_scenes_render(path, theme, tmp_path):
    proc = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(HERE / "shalav_runner.py"), str(path),
         "--theme", theme, "--out", str(tmp_path)],
        capture_output=True, text=True, timeout=120, cwd=tmp_path,
        env={**os.environ, "SHALAV_THEME": theme},
    )
    last = proc.stdout.strip().splitlines()[-1]
    import json

    result = json.loads(last)
    assert result["ok"], result
    for f in result["files"]:
        assert Path(f).stat().st_size > 0
