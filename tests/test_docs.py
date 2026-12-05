"""Run each python example of README.md and docs/*.md and compare its output with the page.

A block marked ``python no-run`` needs a download and is skipped.
"""

import doctest
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
BLOCK = re.compile(r"^```python( no-run)?\n(.*?)^```$", re.MULTILINE | re.DOTALL)


def _blocks():
    cases = []
    for page in PAGES:
        for number, match in enumerate(BLOCK.finditer(page.read_text(encoding="utf-8")), start=1):
            if match.group(1):
                continue
            cases.append(pytest.param(page, match.group(2), id=f"{page.relative_to(ROOT)}#{number}"))
    return cases


@pytest.mark.parametrize("page, code", _blocks())
def test_python_block_matches_its_output(page, code):
    if ">>>" not in code:
        exec(compile(code, str(page), "exec"), {})
        return
    test = doctest.DocTestParser().get_doctest(code, {}, page.name, str(page), 0)
    report = []
    results = doctest.DocTestRunner(verbose=False).run(test, out=report.append)
    assert results.failed == 0, "".join(report)
