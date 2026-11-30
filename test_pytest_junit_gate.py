import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CLI = Path(__file__).with_name("pytest_junit_gate.py")


class GateTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.baseline = Path(directory.name) / "baseline.xml"
        self.current = Path(directory.name) / "current.xml"

    def run_gate(self, baseline_cases="", current_cases=""):
        self.baseline.write_text(f"<testsuite>{baseline_cases}</testsuite>", encoding="utf-8")
        self.current.write_text(
            f"<testsuites><testsuite>{current_cases}</testsuite></testsuites>", encoding="utf-8"
        )
        return self.invoke_gate()

    def invoke_gate(self):
        return subprocess.run(
            [sys.executable, str(CLI), str(self.baseline), str(self.current)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_new_failure_and_setup_error_are_sorted(self):
        result = self.run_gate(
            '<testcase classname="suite" name="test_case[1]" />',
            '<testcase classname="suite" name="test_setup"><error /></testcase>'
            '<testcase classname="suite" name="test_case[1]"><failure /></testcase>',
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "Newly failing (2):",
                "  'suite::test_case[1]'",
                "  'suite::test_setup'",
                "Still failing (0):",
            ],
        )

    def test_only_current_failures_count(self):
        result = self.run_gate(
            '<testcase classname="suite" name="known"><failure /></testcase>'
            '<testcase classname="suite" name="fixed"><failure /></testcase>'
            '<testcase classname="suite" name="gone"><failure /></testcase>',
            '<testcase classname="suite" name="known"><error /></testcase>'
            '<testcase classname="suite" name="fixed" />'
            '<testcase classname="suite" name="skipped"><skipped /></testcase>',
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            ["Newly failing (0):", "Still failing (1):", "  'suite::known'"],
        )

    def test_same_name_in_different_classes_is_a_different_test(self):
        result = self.run_gate(
            '<testcase classname="first" name="same"><failure /></testcase>',
            '<testcase classname="second" name="same"><failure /></testcase>',
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("second::same", result.stdout)

    def test_duplicate_id_is_an_input_error(self):
        duplicate = '<testcase classname="suite" name="same" />' * 2
        for baseline, current in ((duplicate, ""), ("", duplicate)):
            with self.subTest(baseline=bool(baseline)):
                result = self.run_gate(baseline, current)
                self.assertEqual(result.returncode, 2)
                self.assertIn("duplicate testcase ID", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_invalid_reports_have_an_error_message(self):
        self.baseline.write_text("<testsuite />", encoding="utf-8")
        for xml in (
            None,
            "<testsuite>",
            "<unrelated />",
            "<testsuites />",
            "<testsuite><testcase name='missing_classname' /></testsuite>",
        ):
            with self.subTest(xml=xml):
                if xml is not None:
                    self.current.write_text(xml, encoding="utf-8")
                result = self.invoke_gate()
                self.assertEqual(result.returncode, 2)
                self.assertIn("current.xml:", result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
