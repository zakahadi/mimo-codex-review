"""Tests for ScoutAgent."""

from mimo_review.agents.scout import (
    _is_config_path,
    _is_test_path,
    _lang_for,
    scout_from_diff_text,
    split_unified_diff,
)


SAMPLE_DIFF = """diff --git a/src/foo.py b/src/foo.py
index 1234..5678 100644
--- a/src/foo.py
+++ b/src/foo.py
@@ -1,3 +1,5 @@
 def hello():
-    print("hi")
+    print("hello")
+    return True
diff --git a/tests/test_foo.py b/tests/test_foo.py
new file mode 100644
index 0000..abcd
--- /dev/null
+++ b/tests/test_foo.py
@@ -0,0 +1,3 @@
+def test_hello():
+    assert True
"""


def test_lang_for_python():
    assert _lang_for("foo/bar.py") == "python"
    assert _lang_for("server.go") == "go"
    assert _lang_for("README.md") == "markdown"
    assert _lang_for("weirdfile") == "other"


def test_is_test_path():
    assert _is_test_path("tests/test_foo.py")
    assert _is_test_path("src/foo_test.go")
    assert not _is_test_path("src/foo.py")


def test_is_config_path():
    assert _is_config_path("pyproject.toml")
    assert _is_config_path(".env.example")
    assert not _is_config_path("src/foo.py")


def test_split_unified_diff():
    parts = split_unified_diff(SAMPLE_DIFF)
    assert len(parts) == 2
    assert "src/foo.py" in parts[0]
    assert "tests/test_foo.py" in parts[1]


def test_scout_counts():
    target, files = scout_from_diff_text(SAMPLE_DIFF, repo="x/y", ref="PR#1")
    assert target.files_changed == 2
    assert target.total_additions >= 4
    assert target.total_deletions >= 1
    assert files[0].path == "src/foo.py"
    assert files[1].path == "tests/test_foo.py"
    assert files[1].is_test is True
