"""Shared access to problem test files on disk (used by the API and worker)."""
from dataclasses import dataclass
from pathlib import Path

# Where problem test cases live.
PROBLEMS_DIR = Path("problems")

@dataclass
class TestCase:
    number: int
    input_data: str
    expected_output: str

def load_test_cases(problem_id: str) -> list[TestCase]:
    """Read all N.in / N.out pairs for a problem, ordered by case number."""
    tests_dir = PROBLEMS_DIR / problem_id / "tests"
    if not tests_dir.is_dir():
        raise FileNotFoundError(f"No tests directory for problem '{problem_id}'")

    cases: list[TestCase] = []
    for in_file in sorted(tests_dir.glob("*.in")):
        number = int(in_file.stem)
        out_file = in_file.with_suffix(".out")
        if not out_file.exists():
            raise FileNotFoundError(f"Missing {out_file.name} for case {number}")
        cases.append(
            TestCase(
                number=number,
                input_data=in_file.read_text(),
                expected_output=out_file.read_text(),
            )
        )
    if not cases:
        raise FileNotFoundError(f"No test cases found for problem '{problem_id}'")
    return cases

def load_example(problem_id: str) -> TestCase | None:
    """Return test case 1 as the public example, or None if it doesn't exist."""
    base = PROBLEMS_DIR / problem_id / "tests"
    in_file, out_file = base / "1.in", base / "1.out"
    if in_file.exists() and out_file.exists():
        return TestCase(1, in_file.read_text(), out_file.read_text())
    return None
