import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.enums import VerdictEnum

# Where problem test cases live on disk. In AWS this is synced from S3.
PROBLEMS_DIR = Path("problems")

# The sandbox image built from sandbox/Dockerfile.
SANDBOX_IMAGE = "judge-sandbox:latest"

# Resource limits applied to every untrusted run.
MEMORY_LIMIT = "256m"
COMPILE_MEMORY_LIMIT = "512m"  # compiling needs more headroom than running
PIDS_LIMIT = "64"
CPU_LIMIT = "1"

# Reserved exit code: the shell uses it to signal "compilation failed".
COMPILE_FAIL_CODE = 42

# Temp dir for submission code.
JUDGE_TMP_DIR = Path(__file__).resolve().parent.parent / ".judge-tmp"
JUDGE_TMP_DIR.mkdir(exist_ok=True)

# Max bytes of stdout we capture from a submission. 
MAX_OUTPUT_BYTES = 10 * 1024 * 1024  # 10 MB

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

def _normalize(output: str) -> str:
    """Compare leniently: strip trailing spaces and trailing blank lines."""
    lines = [line.rstrip() for line in output.splitlines()]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)

def _kill_container(name: str) -> None:
    try:
        subprocess.run(
            ["docker", "kill", name],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        print(f"[warn] could not kill container {name}: {exc}")

def _run_container(cmd, container_name, test_input, wall_timeout):
    """Run a docker command with bounded stdout capture and a wall-clock limit."""
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        if proc.stdin:
            proc.stdin.write(test_input)
            proc.stdin.close()
    except BrokenPipeError:
        pass

    def _bail(code: int) -> tuple[int, str]:
        if proc.stdout:
            proc.stdout.close()
        _kill_container(container_name)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        return code, "".join(output_chunks)

    output_chunks: list[str] = []
    total = 0
    deadline = time.monotonic() + wall_timeout

    if proc.stdout:
        while True:
            if time.monotonic() > deadline:
                return _bail(-1)  # TLE
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            output_chunks.append(chunk)
            total += len(chunk)
            if total > MAX_OUTPUT_BYTES:
                return _bail(-2)  # output limit exceeded

    remaining = max(0.0, deadline - time.monotonic())
    try:
        exit_code = proc.wait(timeout=remaining or 0.1)
    except subprocess.TimeoutExpired:
        return _bail(-1)  # TLE

    return exit_code, "".join(output_chunks)

def _base_docker_args(name: str, work_dir: str, memory: str) -> list[str]:
    """The locked-down docker run flags shared by every untrusted run."""
    return [
        "docker", "run", "--rm",
        "--name", name,
        "-i",
        "--network", "none",           # no network
        "--memory", memory,
        "--memory-swap", memory,       # no swap, so the memory cap is real
        "--pids-limit", PIDS_LIMIT,    # fork bomb contained
        "--cpus", CPU_LIMIT,
        "--read-only",                 # read-only root fs
        "--tmpfs", "/tmp:size=128m,exec",  # writable scratch; exec to run binary
        "-v", f"{work_dir}:/work:ro",  # user's code, read-only
        SANDBOX_IMAGE,
    ]

def _classify(exit_code, stdout, expected, time_limit_ms, elapsed_ms):
    if exit_code == -1:
        return VerdictEnum.TLE
    if exit_code == 124:         
        return VerdictEnum.TLE
    if exit_code == -2:
        return VerdictEnum.RE    
    if exit_code == 137:
        return VerdictEnum.MLE
    if exit_code == COMPILE_FAIL_CODE:
        return VerdictEnum.CE
    if exit_code != 0:
        return VerdictEnum.RE
    if _normalize(stdout) != _normalize(expected):
        return VerdictEnum.WA
    return None

def run_python_submission(source_code, cases, time_limit_ms):
    with tempfile.TemporaryDirectory(dir=JUDGE_TMP_DIR) as tmp:
        (Path(tmp) / "main.py").write_text(source_code)
        wall_timeout = time_limit_ms / 1000 + 10  # outer safety net, > inner limit
        limit_s = time_limit_ms / 1000

        max_runtime_ms = 0
        for case in cases:
            name = f"judge-{uuid.uuid4().hex}"
            inner = ["timeout", "-k", "2", f"{limit_s}", "python3", "/work/main.py"]
            cmd = _base_docker_args(name, tmp, MEMORY_LIMIT) + inner

            start = time.monotonic()
            exit_code, stdout = _run_container(cmd, name, case.input_data, wall_timeout)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            max_runtime_ms = max(max_runtime_ms, elapsed_ms)

            verdict = _classify(exit_code, stdout, case.expected_output, time_limit_ms, elapsed_ms)
            if verdict is not None:
                runtime = time_limit_ms if verdict == VerdictEnum.TLE else elapsed_ms
                return verdict, runtime

        return VerdictEnum.AC, max_runtime_ms

def run_cpp_submission(source_code, cases, time_limit_ms):
    """Judge C++: compile AND run in one container per case (Option A).

    A shell compiles to /tmp/main; on compile failure it exits with a reserved
    code so we can tell CE apart from RE.
    """
    with tempfile.TemporaryDirectory(dir=JUDGE_TMP_DIR) as tmp:
        (Path(tmp) / "main.cpp").write_text(source_code)
        wall_timeout = time_limit_ms / 1000 + 20  # extra margin for compilation

        # Compile, and only then run. `|| exit 42` marks a compile failure.
        shell = (
            f"g++ -O2 -std=c++17 /work/main.cpp -o /tmp/main 2>/tmp/cerr "
            f"|| exit {COMPILE_FAIL_CODE}; "
            f"timeout -k 2 {time_limit_ms / 1000} /tmp/main"
        )

        max_runtime_ms = 0
        for case in cases:
            name = f"judge-{uuid.uuid4().hex}"
            cmd = _base_docker_args(name, tmp, COMPILE_MEMORY_LIMIT) + ["sh", "-c", shell]

            start = time.monotonic()
            exit_code, stdout = _run_container(cmd, name, case.input_data, wall_timeout)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            max_runtime_ms = max(max_runtime_ms, elapsed_ms)

            verdict = _classify(exit_code, stdout, case.expected_output, time_limit_ms, elapsed_ms)
            if verdict is not None:
                runtime = time_limit_ms if verdict == VerdictEnum.TLE else elapsed_ms
                return verdict, runtime

        return VerdictEnum.AC, max_runtime_ms

RUNNERS = {
    "python": run_python_submission,
    "cpp": run_cpp_submission,
}

def judge_submission(language, source_code, problem_id, time_limit_ms):
    """Judge a submission against all test cases. Return (verdict, runtime_ms)."""
    runner = RUNNERS.get(language)
    if runner is None:
        raise ValueError(f"Unsupported language: {language}")
    cases = load_test_cases(problem_id)
    return runner(source_code, cases, time_limit_ms)
