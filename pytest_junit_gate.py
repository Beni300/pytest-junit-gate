"""Report newly failing tests in two pytest JUnit XML reports."""

import argparse
from pathlib import Path
from xml.etree import ElementTree


def failing_tests(path: Path) -> set[tuple[str, str]]:
    root = ElementTree.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    if root.tag not in {"testsuite", "testsuites"} or not suites:
        raise ValueError("expected a testsuite or testsuites report")

    seen = set()
    failures = set()
    for suite in suites:
        for case in suite.findall("testcase"):
            classname = case.get("classname")
            name = case.get("name")
            if classname is None or not name:
                raise ValueError("each testcase needs a classname and a name")
            test_id = (classname, name)
            if test_id in seen:
                raise ValueError(f"duplicate testcase ID {test_id!r}")
            seen.add(test_id)
            if case.find("failure") is not None or case.find("error") is not None:
                failures.add(test_id)
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    parser.add_argument("baseline", type=Path, help="pytest XML report from the baseline run")
    parser.add_argument("current", type=Path, help="pytest XML report from the current run")
    args = parser.parse_args(argv)

    try:
        path = args.baseline
        baseline = failing_tests(path)
        path = args.current
        current = failing_tests(path)
    except (OSError, ElementTree.ParseError, ValueError, LookupError) as exc:
        parser.error(f"{path}: {exc}")

    newly_failing = current - baseline
    still_failing = current & baseline
    for label, tests in (("Newly failing", newly_failing), ("Still failing", still_failing)):
        print(f"{label} ({len(tests)}):")
        for classname, name in sorted(tests):
            display_id = f"{classname}::{name}"
            print(f"  {display_id!r}")
    return int(bool(newly_failing))


if __name__ == "__main__":
    raise SystemExit(main())
