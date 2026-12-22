"""The tidy-up check finds unused names and leaves used ones alone."""

from scripts.health_check import unused


def test_only_names_used_nowhere_else_are_reported():
    src = "import os\nimport sys\n\ndef gone():\n    return sys.argv\n\ndef kept():\n    return 1\n"
    got = unused({"src/a.py": src, "tests/t.py": "from a import kept\n"})
    assert got == ["unused import os (src/a.py:1)", "unused function gone (src/a.py:4)"]
