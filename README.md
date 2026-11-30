# pytest-junit-gate

Compare a baseline and a current pytest JUnit XML report to see which tests
started failing. The CLI runs on Python 3.10+ with the standard library.

## Use

Generate `baseline.xml` from your baseline revision and `current.xml` from
your current revision with the same pytest options and test selection.
Run the comparison where both reports are available.

```text
python -m pytest --junit-xml=baseline.xml
python -m pytest --junit-xml=current.xml
python pytest_junit_gate.py baseline.xml current.xml
```

The baseline records which failures were already present. A new assertion
failure or setup/teardown error counts as a regression. Passed, skipped and
absent tests do not count as current failures.

| Exit code | Meaning |
| --- | --- |
| `0` | No newly failing tests |
| `1` | At least one newly failing test |
| `2` | Invalid command line or report |

The comparison uses pytest's `classname` and `name`, including parameter IDs.
Duplicate IDs are input errors. Pytest can emit duplicates when a test fails
and its teardown also errors. Use the same JUnit configuration in both runs.
In CI, also check that pytest collected and ran the intended suite. An empty
or partial run can produce a report and the gate only compares what it sees.

## Development

```text
python -m unittest -v
```

Licensed under the [MIT License](LICENSE).
