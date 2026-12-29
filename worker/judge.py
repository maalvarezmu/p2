from dataclasses import dataclass
from pathlib import Path

from app.models import Submission, Problem
from app.enums import VerdictEnum

# Where problem test cases live on disk. 
PROBLEMS_DIR = Path("problems")

@dataclass
class TestCase:
    """One test case: the input fed to the program and the expected output."""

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
        number = int(in_file.stem)  # "1.in" -> 1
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

import subprocess

def _normalize(output: str) -> str:
    """Compare leniently: strip trailing spaces per line and trailing blank lines."""
    lines = [line.rstrip() for line in output.splitlines()]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)

def run_command(
    cmd: list[str],
    test_input: str,
    time_limit_ms: int,
    cwd: str | None = None,
) -> tuple[str, str]:
    """Run a command against one input. Return (status, stdout)."""
    try:
        result = subprocess.run(
            cmd,
            input=test_input,
            capture_output=True,
            text=True,
            timeout=time_limit_ms / 1000,
            cwd=cwd,
        )
    except subprocess.TimeoutExpired:
        return VerdictEnum.TLE, ""

    if result.returncode != 0:
        return VerdictEnum.RE, result.stdout  

    return VerdictEnum.AC, result.stdout

import tempfile
from pathlib import Path as _Path

from app.enums import VerdictEnum

def _check_cases(
    run_one,
    cases: list["TestCase"],
    time_limit_ms: int,
) -> tuple[VerdictEnum, int]:
    """Run every case via run_one(input) -> (status, stdout); decide a verdict.

    run_one hides the language: for Python it's 'python3 -c code', for C++
    it's the compiled binary. Stops at the first failing case.
    """
    import time

    max_runtime_ms = 0
    for case in cases:
        start = time.monotonic()
        status, stdout = run_one(case.input_data)
        elapsed_ms = int((time.monotonic() - start) * 1000)
        max_runtime_ms = max(max_runtime_ms, elapsed_ms)

        if status == VerdictEnum.TLE:
            return VerdictEnum.TLE, time_limit_ms
        if status == VerdictEnum.RE:
            return VerdictEnum.RE, elapsed_ms
        if _normalize(stdout) != _normalize(case.expected_output):
            return VerdictEnum.WA, elapsed_ms

    return VerdictEnum.AC, max_runtime_ms

def run_python_submission(
    source_code: str, cases: list["TestCase"], time_limit_ms: int
) -> tuple[VerdictEnum, int]:
    """Judge a Python submission: no compile step, run directly."""
    def run_one(test_input: str) -> tuple[str, str]:
        return run_command(
            ["python3", "-c", source_code], test_input, time_limit_ms
        )

    return _check_cases(run_one, cases, time_limit_ms)

def run_cpp_submission(
    source_code: str, cases: list["TestCase"], time_limit_ms: int
) -> tuple[VerdictEnum, int]:
    """Judge a C++ submission: compile first (CE on failure), then run."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = _Path(tmp)
        source_file = tmp_path / "main.cpp"
        binary_file = tmp_path / "main"
        source_file.write_text(source_code)

        # Compile. Give the compiler its own timeout.
        compile_proc = subprocess.run(
            ["g++", "-O2", "-std=c++17", str(source_file), "-o", str(binary_file)],
            capture_output=True,
            text=True,
            timeout=10,  # compile time limit
        )
        if compile_proc.returncode != 0:
            return VerdictEnum.CE, 0  # compile error: don't run anything

        def run_one(test_input: str) -> tuple[str, str]:
            return run_command([str(binary_file)], test_input, time_limit_ms)

        return _check_cases(run_one, cases, time_limit_ms)


# Language dispatch: add a language by adding one entry here.
RUNNERS = {
    "python": run_python_submission,
    "cpp": run_cpp_submission,
}

def judge_submission(
    language: str,
    source_code: str,
    problem_id: str,
    time_limit_ms: int,
) -> tuple[VerdictEnum, int]:
    """Judge a submission against all test cases. Return (verdict, runtime_ms)."""
    runner = RUNNERS.get(language)
    if runner is None:
        raise ValueError(f"Unsupported language: {language}")

    cases = load_test_cases(problem_id)
    return runner(source_code, cases, time_limit_ms)